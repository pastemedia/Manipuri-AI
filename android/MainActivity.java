package org.pastemedia.mayek;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.os.Bundle;
import android.webkit.*;
import java.io.IOException;

// No INTERNET permission. A private synthetic origin gives IndexedDB a stable key.
public final class MainActivity extends Activity {
    private static final String ORIGIN = "https://mayek.invalid/";
    private WebView app;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        app = new WebView(this);
        setContentView(app);
        if (android.os.Build.VERSION.SDK_INT >= 35) {
            app.setOnApplyWindowInsetsListener((v, w) -> {
                android.graphics.Insets i = w.getInsets(android.view.WindowInsets.Type.systemBars()
                    | android.view.WindowInsets.Type.ime() | android.view.WindowInsets.Type.displayCutout());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                return w;
            });
        }
        WebSettings s = app.getSettings();
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setBlockNetworkLoads(true);
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        app.setImportantForAutofill(WebView.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        app.addJavascriptInterface(new Object() {
            @JavascriptInterface public void copy(String text) {
                runOnUiThread(() -> {
                    try {
                        ClipboardManager manager = getSystemService(ClipboardManager.class);
                        manager.setPrimaryClip(ClipData.newPlainText("Manipuri", text));
                        app.evaluateJavascript("copyResult(true)", null);
                    } catch (RuntimeException e) {
                        app.evaluateJavascript("copyResult(false)", null);
                    }
                });
            }
        }, "MayekClipboard");
        app.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest req) {
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest req) {
                if (req.isForMainFrame() && ORIGIN.equals(req.getUrl().toString())) {
                    try {
                        return new WebResourceResponse("text/html", "utf-8", getAssets().open("index.html"));
                    } catch (IOException ignored) { }
                }
                return new WebResourceResponse("text/plain", "utf-8", null);
            }
        });
        app.loadUrl(ORIGIN);
    }

    @Override protected void onDestroy() {
        app.removeJavascriptInterface("MayekClipboard");
        app.destroy();
        super.onDestroy();
    }
}
