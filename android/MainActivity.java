package org.pastemedia.mayek;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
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
import android.widget.TextView;
import java.io.ByteArrayInputStream;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;

// Zero INTERNET permission. Uses pure API-26 classes (no API-30 synthetic lambdas) and O(1) 4 MB chunked streaming.
public final class MainActivity extends Activity {
    private static final String ORIGIN = "https://mayek.invalid/";
    private static final int FILE_PICK_CODE = 1001;
    private static final int BG_DARK = 0xFF080D1A;
    private WebView app;
    private ValueCallback<Uri[]> pendingFileCallback;

    private static final class BoundedAssetSlice extends InputStream {
        private final AssetFileDescriptor afd;
        private final FileInputStream fis;
        private long remaining;
        private boolean closed;

        BoundedAssetSlice(AssetFileDescriptor afd, long offset, long length) throws IOException {
            this.afd = afd;
            this.fis = afd.createInputStream();
            this.fis.getChannel().position(afd.getStartOffset() + offset);
            this.remaining = length;
        }

        @Override public int read() throws IOException {
            if (remaining <= 0) return -1;
            int b = fis.read();
            if (b >= 0) remaining--;
            return b;
        }

        @Override public int read(byte[] buf, int off, int len) throws IOException {
            if (remaining <= 0) return -1;
            int toRead = (int) Math.min((long) len, remaining);
            int n = fis.read(buf, off, toRead);
            if (n > 0) remaining -= n;
            return n;
        }

        @Override public void close() throws IOException {
            if (!closed) {
                closed = true;
                try { fis.close(); } finally { afd.close(); }
            }
        }
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        Window win = getWindow();
        if (win != null) {
            win.getDecorView().setBackgroundColor(BG_DARK);
            win.setStatusBarColor(BG_DARK);
            win.setNavigationBarColor(BG_DARK);
        }
        initWebView();
    }

    @SuppressWarnings("deprecation")
    private void initWebView() {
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
                            try {
                                ClipboardManager manager = getSystemService(ClipboardManager.class);
                                if (manager != null) {
                                    manager.setPrimaryClip(ClipData.newPlainText("Manipuri", text));
                                    if (app != null) app.evaluateJavascript("copyResult(true)", null);
                                }
                            } catch (RuntimeException e) {
                                if (app != null) app.evaluateJavascript("copyResult(false)", null);
                            }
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
                    if (pendingFileCallback != null) {
                        pendingFileCallback.onReceiveValue(null);
                    }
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
                    return true;
                }

                @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                    Uri uri = req.getUrl();
                    String path = uri.getPath();
                    if (path == null || "/".equals(path) || "/index.html".equals(path)) {
                        try {
                            return new WebResourceResponse("text/html", "utf-8", getAssets().open("index.html"));
                        } catch (IOException ignored) { }
                    } else if ("/model.meta".equals(path)) {
                        AssetFileDescriptor afd = null;
                        try {
                            afd = getAssets().openFd("model.bin");
                            long size = afd.getLength();
                            byte[] json = ("{\"size\":" + size + "}").getBytes(StandardCharsets.UTF_8);
                            return new WebResourceResponse("application/json", "utf-8", new ByteArrayInputStream(json));
                        } catch (IOException ignored) {
                        } finally {
                            if (afd != null) {
                                try { afd.close(); } catch (IOException ignored) { }
                            }
                        }
                    } else if ("/model.chunk".equals(path)) {
                        try {
                            String offStr = uri.getQueryParameter("off");
                            String lenStr = uri.getQueryParameter("len");
                            long off = offStr != null ? Long.parseLong(offStr) : 0L;
                            long len = lenStr != null ? Long.parseLong(lenStr) : 0L;
                            AssetFileDescriptor afd = getAssets().openFd("model.bin");
                            long total = afd.getLength();
                            if (off < 0 || off >= total) {
                                afd.close();
                                return emptyResponse();
                            }
                            long sliceLen = Math.min(len, total - off);
                            return new WebResourceResponse(
                                "application/octet-stream",
                                null,
                                new BoundedAssetSlice(afd, off, sliceLen)
                            );
                        } catch (IOException | RuntimeException ignored) { }
                    } else if ("/model.bin".equals(path)) {
                        try {
                            return new WebResourceResponse("application/octet-stream", null, getAssets().open("model.bin"));
                        } catch (IOException ignored) { }
                    }
                    return emptyResponse();
                }

                @Override public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                    // Never allow Android default WebViewClient to crash the host Activity on renderer reclaim.
                    if (app == view) {
                        try {
                            app.destroy();
                        } catch (Throwable ignored) { }
                        app = null;
                        showFallback("Mayek AI WebView renderer ran low on memory. Close background apps and tap Retry.", true);
                    }
                    return true;
                }
            });

            app.loadUrl(ORIGIN);
        } catch (Throwable t) {
            showFallback("Android System WebView is unavailable on this device: " + t.getMessage(), false);
        }
    }

    private static WebResourceResponse emptyResponse() {
        return new WebResourceResponse("text/plain", "utf-8", new ByteArrayInputStream(new byte[0]));
    }

    private void showFallback(String message, final boolean allowRetry) {
        TextView tv = new TextView(this);
        tv.setBackgroundColor(BG_DARK);
        tv.setTextColor(0xFFF8FAFC);
        tv.setTextSize(16f);
        tv.setGravity(Gravity.CENTER);
        tv.setPadding(48, 48, 48, 48);
        tv.setText(message);
        if (allowRetry) {
            tv.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    initWebView();
                }
            });
        }
        setContentView(tv);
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
        if (app != null) {
            app.removeJavascriptInterface("MayekClipboard");
            app.destroy();
            app = null;
        }
        super.onDestroy();
    }
}
