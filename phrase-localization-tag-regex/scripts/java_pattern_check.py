#!/usr/bin/env python3
"""Compile the exact Agent-authored Phrase regex file with Java Pattern. Never generate or rewrite it."""
import argparse
import base64
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

JAVA_SRC = r'''import java.util.regex.Pattern;
import java.util.Base64;
import java.nio.charset.StandardCharsets;
public class PhrasePatternCheck {
  public static void main(String[] args) {
    String pattern = new String(Base64.getDecoder().decode(args[0]), StandardCharsets.UTF_8);
    Pattern p = Pattern.compile(pattern);
    System.out.println("PASS Java Pattern compiled: " + p.pattern().length() + " chars");
  }
}'''


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--regex-file", type=Path, required=True,
                   help="Exact single-line Phrase regex authored and consolidated by the Agent")
    a = p.parse_args()
    combined = a.regex_file.read_text(encoding="utf-8").rstrip("\n")
    if not combined:
        raise SystemExit("Regex file is empty; no production expression to compile.")
    if "\n" in combined or "\r" in combined:
        raise SystemExit("Expected one single-line Java Pattern expression per scope/file.")
    if not shutil.which("javac") or not shutil.which("java"):
        try:
            import jpype
            jpype.startJVM()
        except Exception as exc:
            raise SystemExit(
                "ERROR Java toolchain unavailable ({}). Install a JDK 17+ and set "
                "JAVA_HOME or put javac/java on PATH; Java Pattern compilation is a "
                "delivery gate and cannot be skipped.".format(type(exc).__name__))
        jpype.java.util.regex.Pattern.compile(combined)
        print("PASS Java Pattern compiled via JVM:", a.regex_file)
        return
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "PhrasePatternCheck.java").write_text(JAVA_SRC, encoding="utf-8")
        subprocess.run(["javac", "PhrasePatternCheck.java"], cwd=tmp, check=True, capture_output=True, text=True)
        payload = base64.b64encode(combined.encode("utf-8")).decode("ascii")
        result = subprocess.run(["java", "-cp", tmp, "PhrasePatternCheck", payload],
                                cwd=tmp, check=True, capture_output=True, text=True, timeout=30)
    print(result.stdout.strip())
    print("Compiled exact Agent-authored file: " + str(a.regex_file))
    print("Local Java compilation does not prove Phrase server import acceptance.")

if __name__ == "__main__":
    main()
