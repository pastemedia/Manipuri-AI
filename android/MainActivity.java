package org.pastemedia.mayek;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Base64;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;

// Zero INTERNET permission. Uses setBlockNetworkLoads(true) + local shouldInterceptRequest & MayekAsset fallback.
public final class MainActivity extends Activity {
    private static final String ORIGIN = "https://mayek.invalid/";
    private static final String VERSION = "0.3.0-beta.4";
    private static final int FILE_PICK_CODE = 1001;
    private static final int BG_DARK = 0xFF080D1A;
    private static final int MAX_CHUNK = 8 * 1024 * 1024;
    private WebView app;
    private ValueCallback<Uri[]> pendingFileCallback;

    private File crashFile() {
        return new File(getFilesDir(), "last_crash.txt");
    }

    private void installCrashRecorder() {
        final Thread.UncaughtExceptionHandler previous = Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler(new Thread.UncaughtExceptionHandler() {
            @Override public void uncaughtException(Thread t, Throwable e) {
                try {
                    StringWriter sw = new StringWriter();
                    e.printStackTrace(new PrintWriter(sw));
                    String report = "Mayek AI " + VERSION + " · Android " + Build.VERSION.RELEASE
                        + " (API " + Build.VERSION.SDK_INT + ") · " + Build.MANUFACTURER + " " + Build.MODEL
                        + "\nThread: " + t.getName() + "\n\n" + sw;
                    FileOutputStream out = new FileOutputStream(crashFile());
                    out.write(report.getBytes(StandardCharsets.UTF_8));
                    out.close();
                } catch (Throwable ignored) { }
                if (previous != null) previous.uncaughtException(t, e);
            }
        });
    }

    @SuppressWarnings("deprecation")
    private static void applySafeInsets(View root, final int extraL, final int extraT, final int extraR, final int extraB) {
        root.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override public WindowInsets onApplyWindowInsets(View v, WindowInsets w) {
                v.setPadding(
                    w.getSystemWindowInsetLeft() + extraL,
                    w.getSystemWindowInsetTop() + extraT,
                    w.getSystemWindowInsetRight() + extraR,
                    w.getSystemWindowInsetBottom() + extraB
                );
                return w.consumeSystemWindowInsets();
            }
        });
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        installCrashRecorder();
        Window win = getWindow();
        if (win != null) {
            win.getDecorView().setBackgroundColor(BG_DARK);
            win.setStatusBarColor(BG_DARK);
            win.setNavigationBarColor(BG_DARK);
        }
        File crash = crashFile();
        if (crash.isFile()) {
            String text;
            try {
                byte[] b = new byte[(int) Math.min(crash.length(), 64 * 1024)];
                FileInputStream in = new FileInputStream(crash);
                int n = in.read(b);
                in.close();
                text = new String(b, 0, Math.max(0, n), StandardCharsets.UTF_8);
            } catch (IOException e) {
                text = "Previous crash report could not be read.";
            }
            crash.delete();
            showChoice("Mayek AI closed unexpectedly last time.\nPlease copy this report and send it to the developer.\n\n" + text, true);
            return;
        }
        initWebView(false);
    }

    private void initWebView(boolean lite) {
        try {
            FrameLayout container = new FrameLayout(this);
            container.setBackgroundColor(BG_DARK);
            applySafeInsets(container, 0, 0, 0, 0);

            app = new WebView(this);
            app.setBackgroundColor(BG_DARK);
            container.addView(app, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            ));
            setContentView(container);

            WebSettings s = app.getSettings();
            s.setAllowFileAccess(false);
            s.setAllowContentAccess(false);
            // Must remain true when INTERNET permission is absent; shouldInterceptRequest still serves https://mayek.invalid/.
            s.setBlockNetworkLoads(true);
            s.setJavaScriptEnabled(true);
            s.setDomStorageEnabled(true);
            app.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);

            app.addJavascriptInterface(new Object() {
                @JavascriptInterface public void copy(final String text) {
                    runOnUiThread(new Runnable() {
                        @Override public void run() {
                            boolean ok = copyText(text);
                            if (app != null) app.evaluateJavascript("copyResult(" + ok + ")", null);
                        }
                    });
                }
            }, "MayekClipboard");

            app.addJavascriptInterface(new Object() {
                @JavascriptInterface public long size(String name) {
                    String asset = resolveAssetName(name);
                    if (asset == null) return -1L;
                    try {
                        AssetFileDescriptor afd = getAssets().openFd(asset);
                        try {
                            return afd.getLength();
                        } finally {
                            afd.close();
                        }
                    } catch (IOException e) {
                        return -1L;
                    }
                }

                @JavascriptInterface public String chunkB64(String name, long off, int len) {
                    String asset = resolveAssetName(name);
                    if (asset == null) return "";
                    try {
                        byte[] data = readAssetSlice(asset, off, len);
                        return Base64.encodeToString(data, Base64.NO_WRAP);
                    } catch (IOException | RuntimeException e) {
                        return "";
                    }
                }
            }, "MayekAsset");

            app.setWebChromeClient(new WebChromeClient() {
                @Override public boolean onShowFileChooser(
                    WebView webView,
                    ValueCallback<Uri[]> filePathCallback,
                    FileChooserParams fileChooserParams
                ) {
                    if (pendingFileCallback != null) pendingFileCallback.onReceiveValue(null);
                    pendingFileCallback = filePathCallback;
                    try {
                        Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                        intent.addCategory(Intent.CATEGORY_OPENABLE);
                        intent.setType("text/*");
                        startActivityForResult(Intent.createChooser(intent, "Select .txt file"), FILE_PICK_CODE);
                        return true;
                    } catch (RuntimeException e) {
                        pendingFileCallback = null;
                        return false;
                    }
                }
            });

            app.setWebViewClient(new WebViewClient() {
                @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
                    return !"mayek.invalid".equals(req.getUrl().getHost());
                }

                @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                    try {
                        return serve(req.getUrl());
                    } catch (Throwable ignored) {
                        return emptyResponse();
                    }
                }

                @Override public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                    boolean crashed = detail != null && detail.didCrash();
                    teardownWebView();
                    showChoice(crashed
                        ? "The translation engine crashed while starting.\nTry the Lite model, or retry the full 200M model."
                        : "Android stopped the translation engine because the phone ran low on memory.\nClose other apps and retry, or use the Lite model.", false);
                    return true;
                }
            });

            app.loadUrl(lite ? ORIGIN + "?lite=1" : ORIGIN);
        } catch (Throwable t) {
            teardownWebView();
            showChoice("Android System WebView failed to initialize:\n\n" + t, false);
        }
    }

    private static String resolveAssetName(String name) {
        if ("model".equals(name)) return "model.bin";
        if ("compact".equals(name)) return "compact.bin";
        return null;
    }

    private byte[] readAssetSlice(String asset, long off, long len) throws IOException {
        AssetFileDescriptor afd = getAssets().openFd(asset);
        try {
            long total = afd.getLength();
            if (off < 0 || off >= total || len <= 0) return new byte[0];
            int n = (int) Math.min(Math.min(len, MAX_CHUNK), total - off);
            byte[] buf = new byte[n];
            FileInputStream fis = new FileInputStream(afd.getFileDescriptor());
            try {
                FileChannel ch = fis.getChannel();
                ByteBuffer bb = ByteBuffer.wrap(buf);
                long pos = afd.getStartOffset() + off;
                while (bb.hasRemaining()) {
                    int r = ch.read(bb, pos + bb.position());
                    if (r < 0) break;
                }
            } finally {
                fis.close();
            }
            return buf;
        } finally {
            try { afd.close(); } catch (IOException ignored) { }
        }
    }

    private WebResourceResponse serve(Uri uri) throws IOException {
        String path = uri.getPath();
        if (path == null || "/".equals(path) || "/index.html".equals(path)) {
            return new WebResourceResponse("text/html", "utf-8", getAssets().open("index.html"));
        }
        String asset = null;
        if (path.startsWith("/model.")) asset = "model.bin";
        else if (path.startsWith("/compact.")) asset = "compact.bin";
        if (asset == null) return emptyResponse();

        if (path.endsWith(".meta")) {
            AssetFileDescriptor afd = getAssets().openFd(asset);
            long total;
            try {
                total = afd.getLength();
            } finally {
                try { afd.close(); } catch (IOException ignored) { }
            }
            byte[] json = ("{\"size\":" + total + "}").getBytes(StandardCharsets.UTF_8);
            return new WebResourceResponse("application/json", "utf-8", new ByteArrayInputStream(json));
        }
        if (path.endsWith(".chunk")) {
            long off = parseLong(uri.getQueryParameter("off"));
            long len = parseLong(uri.getQueryParameter("len"));
            byte[] buf = readAssetSlice(asset, off, len);
            if (buf.length == 0) return emptyResponse();
            return new WebResourceResponse("application/octet-stream", null, new ByteArrayInputStream(buf));
        }
        return emptyResponse();
    }

    private static long parseLong(String s) {
        try {
            return s == null ? -1L : Long.parseLong(s);
        } catch (NumberFormatException e) {
            return -1L;
        }
    }

    private static WebResourceResponse emptyResponse() {
        return new WebResourceResponse("text/plain", "utf-8", new ByteArrayInputStream(new byte[0]));
    }

    private boolean copyText(String text) {
        try {
            ClipboardManager manager = getSystemService(ClipboardManager.class);
            if (manager == null) return false;
            manager.setPrimaryClip(ClipData.newPlainText("Mayek AI", text));
            return true;
        } catch (RuntimeException e) {
            return false;
        }
    }

    private void teardownWebView() {
        WebView old = app;
        app = null;
        if (old == null) return;
        try {
            ViewGroup parent = (ViewGroup) old.getParent();
            if (parent != null) parent.removeView(old);
            old.removeJavascriptInterface("MayekClipboard");
            old.removeJavascriptInterface("MayekAsset");
            old.destroy();
        } catch (Throwable ignored) { }
    }

    private Button button(String label, View.OnClickListener onClick) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setOnClickListener(onClick);
        return b;
    }

    private void showChoice(final String message, boolean showCopy) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setBackgroundColor(BG_DARK);
        applySafeInsets(box, 36, 24, 36, 24);
        box.setGravity(Gravity.CENTER_HORIZONTAL);

        TextView tv = new TextView(this);
        tv.setTextColor(0xFFF8FAFC);
        tv.setTextSize(15f);
        tv.setTextIsSelectable(true);
        tv.setText(message);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(tv);
        box.addView(scroll, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        if (showCopy) {
            box.addView(button("Copy report", new View.OnClickListener() {
                @Override public void onClick(View v) {
                    copyText(message);
                }
            }));
        }
        box.addView(button("Retry full 200M model", new View.OnClickListener() {
            @Override public void onClick(View v) {
                initWebView(false);
            }
        }));
        box.addView(button("Use Lite model (low memory)", new View.OnClickListener() {
            @Override public void onClick(View v) {
                initWebView(true);
            }
        }));
        setContentView(box);
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == FILE_PICK_CODE) {
            ValueCallback<Uri[]> cb = pendingFileCallback;
            pendingFileCallback = null;
            if (cb != null) {
                Uri uri = (resultCode == RESULT_OK && data != null) ? data.getData() : null;
                cb.onReceiveValue(uri != null ? new Uri[]{uri} : null);
            }
        }
    }

    @Override protected void onDestroy() {
        teardownWebView();
        super.onDestroy();
    }
}
