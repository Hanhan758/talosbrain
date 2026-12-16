"""Offline end-to-end fixtures; no real release, vault, credential or model is accessed."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("release_builder", ROOT / "scripts/build_release_bundle.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
PWSH = os.environ.get("TALOS_TEST_PWSH") or shutil.which("pwsh")
CLI = '#!/usr/bin/env python3\nimport json\nprint(json.dumps({"diagnostic":{"score":100,"summary":{"error_count":0,"warning_count":0}}}))\n'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class InstallChecksumTests(unittest.TestCase):
    def run_case(self, shell, case):
        with tempfile.TemporaryDirectory(prefix="talos-checksum-") as td:
            base = Path(td)
            payload = base / "payload" / "talosbrain-bundle-vtest"
            (payload / "bin").mkdir(parents=True)
            (payload / "bin/talos-brain").write_text(CLI)
            ext = "tar.gz" if shell == "bash" else "zip"
            name = f"talosbrain-bundle-vtest.{ext}"
            archive = base / name
            if shell == "bash":
                with tarfile.open(archive, "w:gz") as f:
                    f.add(payload, arcname=payload.name)
            else:
                with zipfile.ZipFile(archive, "w") as f:
                    f.write(payload / "bin/talos-brain", f"{payload.name}/bin/talos-brain")
            sha = digest(archive.read_bytes())
            url = "https://github.com/Hanhan758/talosbrain/releases/download/vtest/"
            assets = [{"name": name, "browser_download_url": url + name},
                      {"name": "SHA256SUMS.txt", "browser_download_url": url + "SHA256SUMS.txt"}]
            sums = f"{sha}  {name}\n"
            if case == "missing-asset": assets.pop()
            if case == "duplicate-asset": assets.append(assets[-1])
            if case == "duplicate-bundle": assets.append(assets[0])
            if case == "missing-entry": sums = f"{sha}  other-{name}\n"
            if case == "malformed": sums = f"not-a-hash  {name}\n"
            if case == "duplicate-entry": sums *= 2
            if case == "mismatch": sums = f"{'0' * 64}  {name}\n"
            if case == "valid-star": sums = f"{sha.upper()} *{name}\n"
            if case == "valid-crlf": sums = f"{sha}  {name}\r\n"
            (base / "release.json").write_text(json.dumps({"tag_name": "vtest", "assets": assets}))
            (base / "SHA256SUMS.txt").write_bytes(sums.encode())
            target = base / "target"
            env = dict(os.environ, FIXTURE_DIR=str(base), PYTHONDONTWRITEBYTECODE="1", FIXTURE_LOCAL="1" if case == "valid-local" else "0")
            if shell == "bash":
                mockbin = base / "mockbin"; mockbin.mkdir()
                curl = mockbin / "curl"
                curl.write_text('#!' + sys.executable + '\n' + '''import os,sys,shutil
from pathlib import Path
p=Path(os.environ['FIXTURE_DIR']); args=sys.argv[1:]
if os.environ['FIXTURE_LOCAL'] == '1': raise SystemExit(98)
if '-o' in args:
    dest=Path(args[args.index('-o')+1]); name=next(a.rsplit('/',1)[-1] for a in args if a.startswith('https://'))
    shutil.copyfile(p/name,dest)
else: print((p/'release.json').read_text())
''')
                curl.chmod(0o755)
                env['PATH'] = str(mockbin) + os.pathsep + env['PATH']
                cmd = ["bash", str(ROOT / "install.sh"), "--target", str(target), "--json"]
                if case == "valid-local": cmd += ["--bundle-file", str(archive)]
            else:
                wrapper = base / "invoke.ps1"
                wrapper.write_text('''function Invoke-RestMethod { param($Uri,$Headers) if($env:FIXTURE_LOCAL -eq '1'){throw 'Offline must not fetch'}; Get-Content -Raw (Join-Path $env:FIXTURE_DIR 'release.json') | ConvertFrom-Json }
function Invoke-WebRequest { param($Uri,$OutFile) Copy-Item -LiteralPath (Join-Path $env:FIXTURE_DIR ([Uri]$Uri).Segments[-1]) -Destination $OutFile }
if($env:FIXTURE_LOCAL -eq '1'){ & $args[0] -Target $args[1] -BundleFile $args[2] -Json } else { & $args[0] -Target $args[1] -Json }
exit $LASTEXITCODE
''')
                cmd = [PWSH, "-NoProfile", "-File", str(wrapper), str(ROOT / "install.ps1"), str(target), str(archive)]
            # PowerShell emits UTF-8 diagnostics even under a legacy Windows locale.
            proc = subprocess.run(cmd, env=env, capture_output=True, encoding="utf-8", timeout=30)
            valid = case.startswith("valid")
            self.assertEqual(proc.returncode == 0, valid, proc.stdout + proc.stderr)
            if valid:
                self.assertTrue((target / ".talos/manifest.json").is_file())
            else:
                self.assertFalse(target.exists(), proc.stdout + proc.stderr)
                self.assertIn('"ok"', proc.stdout)

    @unittest.skipIf(os.name == "nt", "Bash installer targets macOS/Linux")
    def test_bash_online_gate(self):
        for case in ["valid", "valid-star", "valid-crlf", "valid-local", "missing-asset", "duplicate-asset", "duplicate-bundle", "missing-entry", "malformed", "duplicate-entry", "mismatch"]:
            with self.subTest(case=case): self.run_case("bash", case)

    @unittest.skipUnless(PWSH, "PowerShell runtime unavailable")
    def test_powershell_online_gate(self):
        for case in ["valid", "valid-star", "valid-crlf", "valid-local", "missing-asset", "duplicate-asset", "duplicate-bundle", "missing-entry", "malformed", "duplicate-entry", "mismatch"]:
            with self.subTest(case=case): self.run_case("powershell", case)


class ReleaseSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="talos-release-inputs-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.engine = self.base / 'engine'; self.engine.mkdir()
        self.plugin = self.base / 'plugin'; self.plugin.mkdir()
        self.manifest = self.base / 'approved.json'
        self.data = {"schema_version": 1, "engine": {}, "plugin": {}}
        for i in range(11): self.add('engine', f'07-模板/standard-{i}.md', f'# Standard {i}\n'.encode())
        self.add('engine', 'bin/talos-brain', CLI.encode())
        self.add('engine', 'System/contracts/schema.json', b'{}\n')
        self.add('plugin', 'manifest.json', b'{"id":"talos-brain"}\n')
        self.add('plugin', 'main.js', b'/* synthetic plugin artifact */\n')
        self.add('plugin', 'styles.css', b'/* synthetic styles */\n')

    def add(self, kind, rel, content):
        path = getattr(self, kind) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        self.data[kind][rel] = digest(content)
        self.manifest.write_text(json.dumps(self.data))

    def read(self):
        self.manifest.write_text(json.dumps(self.data))
        return builder._approved_source_bytes(self.manifest, self.engine, self.plugin)

    def test_full_build_only_packages_reviewed_files(self):
        self.add('engine', 'System/organs/allowed.py', b'# synthetic engine\n')
        extra = self.engine / '07-模板/private-extra.pdf'; extra.write_bytes(b'NOT FOR RELEASE')
        (self.engine / 'System/organs/extra.txt').write_text('NOT FOR RELEASE')
        # An unlisted link is not followed at all, nor admitted into the archive.
        try:
            (self.engine / '07-模板/unlisted-link').symlink_to(extra)
        except OSError:
            pass  # Link rejection has its own test; Windows may lack link privilege.
        out = self.base / 'out'
        result = builder.build_bundle('test', ROOT, self.engine, self.plugin, out, self.manifest)
        self.assertTrue(result['ok'])
        with zipfile.ZipFile(result['zip']) as z:
            names=z.namelist()
            self.assertEqual(sum('/07-模板/standard-' in n for n in names),11)
            self.assertFalse(any('extra' in n or 'unlisted-link' in n for n in names))
            self.assertTrue(any(n.endswith('/System/organs/allowed.py') for n in names))
        for archive in [result['zip'],result['tar_gz']]:
            self.assertIn(digest(Path(archive).read_bytes()), Path(result['sha256sums']).read_text())

    def test_changed_hash_fails_before_copy(self):
        (self.engine / '07-模板/standard-0.md').write_text('changed')
        with self.assertRaisesRegex(ValueError,'hash changed'): self.read()

    def test_listed_symlink_rejected(self):
        original=self.engine / '07-模板/standard-0.md'
        data=original.read_bytes(); original.unlink()
        other=self.base / 'same-content';other.write_bytes(data)
        try:
            original.symlink_to(other)
        except OSError as err:
            self.skipTest(f'Host lacks symlink privilege: {err}')
        with self.assertRaisesRegex(ValueError,'links cannot'): self.read()

    def test_generated_or_private_paths_not_approved(self):
        for rel in ['../outside.md','07-模板/extra/sub.md','System/Identity/private.md','System/contracts/soul-locks.json']:
            with self.subTest(rel=rel):
                self.data['engine'][rel] = '0'*64
                with self.assertRaises(ValueError): self.read()
                del self.data['engine'][rel]

    def test_manifest_required_and_duplicates_rejected(self):
        self.manifest.write_text('{"schema_version":1,"schema_version":1,"engine":{},"plugin":{}}')
        with self.assertRaisesRegex(ValueError,'duplicate'):
            builder._approved_source_bytes(self.manifest,self.engine,self.plugin)
        self.manifest.unlink()
        with self.assertRaises(FileNotFoundError):
            builder._approved_source_bytes(self.manifest,self.engine,self.plugin)


if __name__ == '__main__': unittest.main()
