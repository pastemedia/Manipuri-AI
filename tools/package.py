"""Build offline Windows, Android, and Web clients (supports compact MTK1 and 200M MTK2)."""
import argparse
import base64
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

OUT = Path("dist")
WORK = Path(".work")
VERSION = "0.3.0-beta.6"
BETA_MODEL = "7e669caa606007373899a13bf03473a2393c4ba39d7c14b3a104c7520fb4ef39"


def read(path):
    return Path(path).read_text(encoding="utf8")


def run(*args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, **kwargs)


def is_external_mtk2(weights: bytes) -> bool:
    return weights.startswith(b"MTK2")


def html(weights, fingerprint, lite_fingerprint=""):
    mtk2 = is_external_mtk2(weights)
    if not mtk2:
        if 4 * ((len(weights) + 2) // 3) > 50_000_000 or not weights.startswith(b"MTK1"):
            raise ValueError("Invalid or oversized MTK1 model")
    elif len(weights) > 250_000_000:
        raise ValueError("Oversized MTK2 model")
    wasm_mvp = Path("target/wasm32-unknown-unknown/release/mayek.wasm").read_bytes()
    simd = Path("target/wasm32-unknown-unknown/release/mayek_simd.wasm")
    wasm = simd.read_bytes() if simd.is_file() else wasm_mvp
    icon_path = Path("android/res/mipmap-xhdpi/ic_launcher.png")
    icon_bytes = icon_path.read_bytes() if icon_path.is_file() else b""
    markup = read("ui/index.html")
    weights_tag = "EXTERNAL:model.bin" if mtk2 else base64.b64encode(weights).decode("ascii")
    for tag, value in {
        "APP": read("ui/app.js"),
        "STORAGE": read("ui/storage.js"),
        "SECTIONS": read("ui/sections.js"),
        "WORKER": read("ui/worker.js"),
        "LICENSE": escape(read(WORK / "OFL.txt")),
        "HASH_LITE": lite_fingerprint,
        "HASH": fingerprint,
        "VERSION": fingerprint[:12],
        "ENGINE_MVP": wasm_mvp,
        "ENGINE": wasm,
        "FONT": (WORK / "mayek.ttf").read_bytes(),
        "ICON": icon_bytes,
        "WEIGHTS": weights_tag,
    }.items():
        if isinstance(value, bytes):
            value = base64.b64encode(value).decode("ascii")
        markup = markup.replace("@@" + tag + "@@", value)
    if "@@" in markup:
        raise ValueError("Incomplete template")
    return markup.encode("utf-8")


def windows(page, model_path):
    cmd = [
        "rustc",
        "--edition",
        "2021",
        "-O",
        "windows/launcher.rs",
        "-o",
        OUT / "Mayek.exe",
    ]
    win_obj = Path("windows/mayek_icon.o")
    if win_obj.is_file():
        cmd += ["-C", f"link-arg={win_obj.resolve()}"]
    run(
        *cmd,
        env=dict(
            os.environ,
            MAYEK_PAGE=str(page.resolve()),
            MAYEK_MODEL=str(model_path.resolve()),
        ),
    )


def android(page, model_path, mtk2, args, temp, lite_path=None):
    java, android_jar, tools = args.jdk / "bin", args.platform / "android.jar", args.tools
    classes, assets, compiled_res = temp / "classes", temp / "assets", temp / "res.zip"
    classes.mkdir()
    assets.mkdir()
    (assets / "index.html").write_bytes(page.read_bytes())

    run(
        java / "javac.exe",
        "-encoding",
        "UTF-8",
        "--release",
        "8",
        "-classpath",
        android_jar,
        "-d",
        classes,
        "android/MainActivity.java",
    )
    run(
        java / "java.exe",
        "-cp",
        tools / "lib/d8.jar",
        "com.android.tools.r8.D8",
        "--lib",
        android_jar,
        "--min-api",
        26,
        "--output",
        temp,
        *classes.rglob("*.class"),
    )

    unsigned, aligned = temp / "unsigned.apk", temp / "aligned.apk"
    aapt2 = tools / "aapt2.exe"
    res_dir = Path("android/res")
    if aapt2.is_file() and res_dir.is_dir():
        run(aapt2, "compile", "--dir", res_dir, "-o", compiled_res)
        run(
            aapt2,
            "link",
            "-o",
            unsigned,
            "-I",
            android_jar,
            "--manifest",
            "android/AndroidManifest.xml",
            "-A",
            assets,
            "--auto-add-overlay",
            compiled_res,
        )
    else:
        run(
            tools / "aapt.exe",
            "package",
            "-f",
            "-M",
            "android/AndroidManifest.xml",
            "-I",
            android_jar,
            "-A",
            assets,
            "-F",
            unsigned,
        )

    with zipfile.ZipFile(unsigned, "a") as z:
        z.write(temp / "classes.dex", "classes.dex", compress_type=zipfile.ZIP_DEFLATED)
        if mtk2:
            # ZIP_STORED allows Android AssetManager.openFd("model.bin") O(1) seek with 0 MB native RAM!
            z.write(model_path, "assets/model.bin", compress_type=zipfile.ZIP_STORED)
            if lite_path:
                z.write(lite_path, "assets/compact.bin", compress_type=zipfile.ZIP_STORED)

    run(tools / "zipalign.exe", "-p", "-f", "4", unsigned, aligned)
    key = args.beta_keystore or WORK / "debug.keystore"
    if not args.beta_keystore and not key.exists():
        run(
            java / "keytool.exe",
            "-genkeypair",
            "-alias",
            "pilot",
            "-keyalg",
            "RSA",
            "-keysize",
            "2048",
            "-keystore",
            key,
            "-storepass",
            "android",
            "-keypass",
            "android",
            "-validity",
            "3650",
            "-dname",
            "CN=Local Mayek Debug",
        )
    signer = [java / "java.exe", "-jar", tools / "lib/apksigner.jar"]
    apk = OUT / ("Mayek-beta.apk" if args.beta_keystore else "Mayek-debug.apk")
    password = "env:MAYEK_SIGN_PASS" if args.beta_keystore else "pass:android"
    run(*signer, "sign", "--ks", key, "--ks-pass", password, "--out", apk, aligned)
    run(*signer, "verify", "--verbose", apk)
    run(tools / "zipalign.exe", "-c", "-p", "4", apk)
    with zipfile.ZipFile(apk) as z:
        if z.read("assets/index.html") != page.read_bytes():
            raise ValueError("Android asset mismatch")
        if "resources.arsc" in z.namelist() and z.getinfo("resources.arsc").compress_type != zipfile.ZIP_STORED:
            raise ValueError("Android 11+ requires uncompressed resources.arsc")
        if mtk2:
            info = z.getinfo("assets/model.bin")
            if info.file_size != model_path.stat().st_size or info.compress_type != zipfile.ZIP_STORED:
                raise ValueError("Android 200M model.bin must be uncompressed ZIP_STORED for openFd")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("--jdk", type=Path, default=WORK / "jdk-17.0.21.1+2")
    parser.add_argument("--platform", type=Path, default=WORK / "android-35")
    parser.add_argument("--tools", type=Path, default=WORK / "android-15")
    parser.add_argument("--lite", type=Path, default=WORK / "round4" / "mayek.bin",
                        help="Compact MTK1 model bundled in the APK as a low-memory fallback")
    parser.add_argument("--web-only", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument(
        "--beta-keystore",
        type=Path,
        help="Sign the reviewed beta with a private keystore and MAYEK_SIGN_PASS",
    )
    args = parser.parse_args()
    OUT = args.out
    OUT.mkdir(exist_ok=True, parents=True)
    weights = args.model.read_bytes()
    mtk2 = is_external_mtk2(weights)
    fingerprint = sha256(weights).hexdigest()
    if args.beta_keystore:
        if fingerprint != BETA_MODEL or args.web_only:
            parser.error("The signed beta needs the reviewed Round 4 package and both clients")
        if not args.beta_keystore.is_file() or not os.environ.get("MAYEK_SIGN_PASS"):
            parser.error("Set MAYEK_SIGN_PASS and supply the beta keystore")
    lite_path = args.lite if (mtk2 and args.lite and args.lite.is_file()) else None
    lite_fp = sha256(lite_path.read_bytes()).hexdigest() if lite_path else ""
    page = OUT / "Mayek.html"
    page.write_bytes(html(weights, fingerprint, lite_fp))
    artifacts = [page]
    if mtk2:
        ext_bin = OUT / "model.bin"
        if args.model.resolve() != ext_bin.resolve():
            shutil.copyfile(args.model, ext_bin)
        artifacts.append(ext_bin)
    if not args.web_only:
        windows(page, args.model)
        with tempfile.TemporaryDirectory(dir=WORK) as d:
            android(page, args.model, mtk2, args, Path(d), lite_path)
        artifacts += [
            OUT / "Mayek.exe",
            OUT / ("Mayek-beta.apk" if args.beta_keystore else "Mayek-debug.apk"),
        ]
    manifest = dict(
        version=VERSION,
        engine="IndicTrans2-200M-MTK2" if mtk2 else "Round4-MTK1",
        beta_signed=bool(args.beta_keystore),
        model_sha256=fingerprint,
        model_bytes=len(weights),
        embedded_base64_bytes=0 if mtk2 else 4 * ((len(weights) + 2) // 3),
        artifacts={p.name: sha256(p.read_bytes()).hexdigest() for p in artifacts},
    )
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(json.dumps(manifest, indent=2))
