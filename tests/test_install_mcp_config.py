"""Offline installer regression with a synthetic CLI and no personal vaults."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY_CONFIG = {
    "mcpServers": {
        "other": {"command": "placeholder", "env": {"TEST_MARKER": "preserve"}},
        "talos-brain": {
            "command": "old-python",
            "args": ["-B", "old-directory/bin/talos-brain", "mcp"],
            "env": {"TEST_MODE": "explicit"},
            "cwd": "custom-working-directory",
        },
    },
    "privateExtension": {"enabled": False, "tags": ["保留"]},
}


def encoded(data):
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def windows_dacl(powershell, path, protect=False):
    command = """
    $ErrorActionPreference = 'Stop'
    $acl = Get-Acl -LiteralPath $env:TALOS_TEST_ACL_PATH
    if ($env:TALOS_TEST_PROTECT_ACL -eq '1') {
      # Keep effective grants, but disable inheritance on this disposable file.
      $acl.SetAccessRuleProtection($true, $true)
      Set-Acl -LiteralPath $env:TALOS_TEST_ACL_PATH -AclObject $acl
      $acl = Get-Acl -LiteralPath $env:TALOS_TEST_ACL_PATH
    }
    $acl.GetSecurityDescriptorSddlForm([System.Security.AccessControl.AccessControlSections]::Access)
    """
    env = dict(os.environ, TALOS_TEST_ACL_PATH=str(path), TALOS_TEST_PROTECT_ACL=str(int(protect)))
    result = subprocess.run([powershell, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command],
                            env=env, text=True, capture_output=True, check=True, timeout=20)
    return result.stdout.strip()


def assert_installed_cli_path(actual, target):
    expected = target / "bin" / "talos-brain"
    actual_path = Path(actual)
    context = f"actual={str(actual_path)!r}; expected={str(expected)!r}"
    assert expected.is_file(), f"Fixture CLI missing: {context}"
    assert actual_path.is_file(), f"Generated CLI missing: {context}"
    # The installer and Python fixture can spell the same Windows path
    # differently (for example, a short directory alias). Require identity.
    assert actual_path.samefile(expected), f"CLI points to a different file: {context}"


def check_home(work, installer, helper):
    ps = os.environ.get("TALOS_TEST_POWERSHELL") or shutil.which("pwsh")
    bash = shutil.which("bash")
    if installer == "powershell" and not ps:
        raise RuntimeError("PowerShell test requested but pwsh is unavailable")
    if installer == "bash" and not bash:
        raise RuntimeError("Bash test requested but bash is unavailable")
    stage = work / "package"
    entry = stage / "bin" / "talos-brain"
    entry.parent.mkdir(parents=True)
    entry.write_text(
        'import json\nprint(json.dumps({"diagnostic": {"score": 100}}))\n',
        encoding="utf-8",
    )

    if installer == "powershell":
        bundle = work / "talosbrain-bundle-v0.test.zip"
        with zipfile.ZipFile(bundle, "w") as output:
            output.write(entry, "package/bin/talos-brain")
    else:
        bundle = work / "talosbrain-bundle-v0.test.tar.gz"
        with tarfile.open(bundle, "w:gz") as output:
            output.add(stage, arcname="package")

    def run_installer(target, status, is_upgrade, expect_warning=False):
        if installer == "powershell":
            command = [
                ps, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(ROOT / "install.ps1"),
                "-Target", str(target), "-BundleFile", str(bundle), "-Json",
            ]
        else:
            command = [
                bash, str(ROOT / "install.sh"), "--target", str(target), "--bundle-file",
                str(bundle), "--json",
            ]
        result = subprocess.run(command, cwd=work, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=45)
        assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
        receipt = json.loads(result.stdout.strip())
        assert receipt["engine_mode"] == "full", receipt
        assert receipt["adapters_compiled"] is True, receipt
        assert receipt["is_upgrade"] is is_upgrade, receipt
        assert receipt["mcp_config_status"] == status, (receipt, result.stderr)
        assert (status in result.stderr) is expect_warning, result.stderr

    def existing_config(name, content):
        target = work / name
        (target / ".talos").mkdir(parents=True)
        (target / ".talos" / "manifest.json").write_text("{}", encoding="utf-8")
        config = target / ".mcp.json"
        config.write_bytes(content)
        return target, config

    fresh = work / "new vault"
    run_installer(fresh, "created", is_upgrade=False)
    config = fresh / ".mcp.json"
    record = json.loads(config.read_text(encoding="utf-8"))
    entry = record["mcpServers"]["talos-brain"]
    assert Path(entry["command"]).is_file(), entry
    assert len(entry["args"]) == 3 and entry["args"][::2] == ["-B", "mcp"], entry
    assert_installed_cli_path(entry["args"][1], fresh)
    content = config.read_bytes()
    run_installer(fresh, "unchanged", is_upgrade=True)
    assert config.read_bytes() == content
    assert not list(fresh.glob(".talos/backups/*/.mcp.json"))
    print(f"[{installer}] PASS: fresh install and idempotent rerun")

    legacy = b"\xef\xbb\xbf" + encoded(LEGACY_CONFIG)
    migrated, config = existing_config("moved vault 测试", legacy)
    original_dacl = None
    if os.name == "nt":
        original_dacl = windows_dacl(ps, config, protect=True)
        assert original_dacl.startswith("D:P"), original_dacl
    else:
        config.chmod(0o640)
    run_installer(migrated, "updated", is_upgrade=True)
    new_config = json.loads(config.read_text(encoding="utf-8"))
    expected = json.loads(encoded(LEGACY_CONFIG))
    expected_server = expected["mcpServers"]["talos-brain"]
    expected_server["command"] = new_config["mcpServers"]["talos-brain"]["command"]
    actual_cli = new_config["mcpServers"]["talos-brain"]["args"][1]
    assert_installed_cli_path(actual_cli, migrated)
    expected_server["args"][1] = actual_cli
    assert expected == new_config, new_config
    assert Path(expected_server["command"]).is_file()
    if os.name != "nt":
        assert config.stat().st_mode & 0o777 == 0o640
    backups = list(migrated.glob(".talos/backups/*/.mcp.json"))
    assert len(backups) == 1 and backups[0].read_bytes() == legacy, backups
    if os.name == "nt":
        assert windows_dacl(ps, config) == original_dacl
        assert windows_dacl(ps, backups[0]) == original_dacl
    else:
        assert backups[0].stat().st_mode & 0o777 == 0o600
    assert not list(migrated.glob(".mcp.*.tmp"))
    print(f"[{installer}] PASS: upgrade preserves other services, custom fields and original backup; paths changed")

    late = work / "config appeared during fresh install"
    late.mkdir()
    late_config = late / ".mcp.json"
    late_config.write_bytes(legacy)
    result = subprocess.run([sys.executable, "-I", "-B", "-", str(late)], input=helper,
                            text=True, capture_output=True, check=True, timeout=15)
    assert result.stdout.strip() == "preserved_changed", result.stdout
    assert late_config.read_bytes() == legacy
    print(f"[{installer}] PASS: no upgrade backup context means existing config is untouched")

    # Check the documented post-failure state without forcing a Win32 filesystem failure.
    namespace = {}
    exec(helper.split("\n\ntry:\n    target = ", 1)[0], namespace)
    restore = namespace["restore_missing_windows_config"]
    backup = work / "moved config backup.json"
    missing = work / "missing config.json"
    backup.write_bytes(legacy)
    restore(missing, backup)
    assert missing.read_bytes() == legacy and not backup.exists()
    backup.write_bytes(b"original")
    restore(missing, backup)
    assert missing.read_bytes() == legacy and backup.read_bytes() == b"original"
    print(f"[{installer}] PASS: simulated Windows partial-swap failure recovers only when destination is missing")

    untouched = [
        ("other service only", encoded({"mcpServers": {"another": {"command": "test"}}}),
         "preserved_unmanaged"),
        ("same-name HTTP service", encoded({"mcpServers": {"talos-brain": {
            "type": "http", "url": "https://example.invalid/mcp",
        }}}), "preserved_unmanaged"),
        ("broken JSON", b'{"mcpServers":{"talos-brain":', "preserved_invalid"),
        ("duplicate keys", b'{"mcpServers": {}, "mcpServers": {}}', "preserved_invalid"),
    ]
    for name, original, status in untouched:
        target, config = existing_config(name, original)
        run_installer(target, status, is_upgrade=True, expect_warning=True)
        assert config.read_bytes() == original
        assert not list(target.glob(".talos/backups/*/.mcp.json"))
        print(f"[{installer}] PASS: {name} stays byte-for-byte unchanged")


def check_embedded_helpers():
    bash = (ROOT / "install.sh").read_text(encoding="utf-8")
    powershell = (ROOT / "install.ps1").read_text(encoding="utf-8-sig")
    left = bash.split("<<'TALOS_MCP_PY'\n", 1)[1].split("\nTALOS_MCP_PY\n", 1)[0]
    right = powershell.split("$McpPatch = @'\n", 1)[1].split("\n'@\n", 1)[0]
    assert left == right, "Shell and PowerShell MCP helpers must match"
    compile(left, filename="embedded_mcp_helper", mode="exec")
    print("[installers] PASS: embedded MCP helpers are identical and valid Python")
    return left


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", choices=("bash", "powershell"), required=True)
    args = parser.parse_args()
    helper = check_embedded_helpers()
    with tempfile.TemporaryDirectory(prefix="talosbrain-mcp-test-") as tmp:
        check_home(Path(tmp), args.installer, helper)


if __name__ == "__main__":
    main()
