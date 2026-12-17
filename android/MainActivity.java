package org.pastemedia.mayek;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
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

// Zero INTERNET permission. API-26 safe. Model is read with positional pread in <=4 MB chunks.
public final class MainActivity extends Activity {
    private static final String ORIGIN = "https://mayek.invalid/";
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
                    String report = "Mayek AI " + BuildInfo.VERSION + " · Android " + Build.VERSION.RELEASE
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

    private static final class BuildInfo {
        static final String VERSION = "0.3.0-beta.3";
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

    @SuppressWarnings("deprecation")
    private void initWebView(boolean lite) {
        try {
            app = new WebView(this);
            app.setBackgroundColor(BG_DARK);
            setContentView(app);

            app.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
                @Override public WindowInsets onApplyWindowInsets(View v, WindowInsets w) {
                    v.setPadding(
                        w.getSystemWindowInsetLeft(),
                        w.getSystemWindowInsetTop(),
                        w.getSystemWindowInsetRight(),
                        w.getSystemWindowInsetBottom()
                    );
                    return w.consumeSystemWindowInsets();
                }
            });

            WebSettings s = app.getSettings();
            s.setAllowFileAccess(false);
            s.setAllowContentAccess(false);
            s.setBlockNetworkLoads(false);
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
                    // Allow in-app reloads (e.g. ?lite=1); block every external link.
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
            showChoice("Android System WebView is unavailable or outdated on this device.\nUpdate \"Android System WebView\" from the Play Store, then retry.\n\n" + t, false);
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

        AssetFileDescriptor afd = getAssets().openFd(asset);
        try {
            long total = afd.getLength();
            if (path.endsWith(".meta")) {
                byte[] json = ("{\"size\":" + total + "}").getBytes(StandardCharsets.UTF_8);
                return new WebResourceResponse("application/json", "utf-8", new ByteArrayInputStream(json));
            }
            if (path.endsWith(".chunk")) {
                long off = parseLong(uri.getQueryParameter("off"));
                long len = parseLong(uri.getQueryParameter("len"));
                if (off < 0 || off >= total || len <= 0) return emptyResponse();
                int n = (int) Math.min(Math.min(len, MAX_CHUNK), total - off);
                byte[] buf = new byte[n];
                FileInputStream fis = new FileInputStream(afd.getFileDescriptor());
                try {
                    FileChannel ch = fis.getChannel();
                    ByteBuffer bb = ByteBuffer.wrap(buf);
                    long pos = afd.getStartOffset() + off;
                    while (bb.hasRemaining()) {
                        int r = ch.read(bb, pos + bb.position()); // positional pread: independent of stream offset
                        if (r < 0) break;
                    }
                } finally {
                    fis.close();
                }
                return new WebResourceResponse("application/octet-stream", null, new ByteArrayInputStream(buf));
            }
            return emptyResponse();
        } finally {
            try { afd.close(); } catch (IOException ignored) { }
        }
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
        box.setPadding(40, 64, 40, 40);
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
