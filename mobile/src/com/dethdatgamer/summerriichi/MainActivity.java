package com.dethdatgamer.summerriichi;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayInputStream;
import org.json.JSONObject;
import org.json.JSONException;
import java.net.URL;
import java.net.HttpURLConnection;
import java.io.InputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.Collections;

/** A full-screen page that runs the game from the files inside the app. No internet needed. */
public class MainActivity extends Activity {
    private static final String HOME = "https://appassets.androidplatform.net/";
    private static final int SONGS = 1;
    private static boolean light;              // Android once ran out of memory for the page
    private WebView web;
    private ValueCallback<Uri[]> waiting;      // the page, while songs are being picked

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (Build.VERSION.SDK_INT >= 28) {      // use the whole screen, next to the camera hole too
            try {
                WindowManager.LayoutParams p = getWindow().getAttributes();
                WindowManager.LayoutParams.class.getField("layoutInDisplayCutoutMode").setInt(p, 1);
                getWindow().setAttributes(p);
            } catch (ReflectiveOperationException old) {
                // then the strip beside the hole stays dark
            }
        }
        web = new WebView(this);
        web.setBackgroundColor(0xff16241f);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);          // remembers the chosen tiles
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setTextZoom(100);
        forgetOldPages();
        web.setWebViewClient(new WebViewClient() {
            /** Android 8 and later: the page was stopped, usually to free memory. Start it again, lighter. */
            public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail detail) {
                if (light) return false;        // it already was: let the app close instead of trying for ever
                light = true;
                recreate();
                return true;
            }

            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                String url = r.getUrl().toString();
                if (url.startsWith(HOME)) {
                    String path = r.getUrl().getPath().substring(1);
                    try {
                        return new WebResourceResponse(type(path), null, 200, "OK",
                                Collections.singletonMap("Cache-Control", "no-cache"), getAssets().open("web/" + path));
                    } catch (IOException missing) {
                        // falls through to "not found"
                    }
                }
                if (url.startsWith("https://") && !url.startsWith(HOME)) return null;     // music from a link
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null,
                        new ByteArrayInputStream(new byte[0]));
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> answer, FileChooserParams p) {
                if (waiting != null) waiting.onReceiveValue(null);
                waiting = answer;
                Intent pick = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("audio/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                try {
                    startActivityForResult(Intent.createChooser(pick, "Pick your songs"), SONGS);
                } catch (ActivityNotFoundException none) {
                    waiting = null;
                    return false;
                }
                return true;
            }
        });
        web.addJavascriptInterface(new Host(), "host");
        setContentView(web);
        web.loadUrl(HOME + (light ? "index.html#light" : "index.html"));
    }

    /** After an update, nothing saved from the version before may be shown.  Settings and songs stay. */
    private void forgetOldPages() {
        try {
            String now = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            SharedPreferences seen = getSharedPreferences("app", MODE_PRIVATE);
            if (!now.equals(seen.getString("version", ""))) {
                web.clearCache(true);
                seen.edit().putString("version", now).apply();
            }
        } catch (PackageManager.NameNotFoundException never) {
            web.clearCache(true);
        }
    }

    /** What the page can ask the app to do: follow the way the phone is held, or stay one way. */
    private final class Host {
        /** Shows a site in the phone's browser. */
        @JavascriptInterface
        public void open(String url) {
            if (!url.startsWith("https://")) return;
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE));
            } catch (RuntimeException none) {
                // no browser on this phone
            }
        }

        /** Fetches a page somebody asked to play music from, and hands its text to the game. */
        @JavascriptInterface
        public void read(final String url) {
            if (!url.startsWith("https://")) return;
            new Thread() {
                @Override
                public void run() {
                    String answer = "{}";
                    try {
                        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                        c.setConnectTimeout(12000);
                        c.setReadTimeout(12000);
                        c.setRequestProperty("User-Agent", "Mozilla/5.0 (compatible; SummerRiichi)");
                        try {
                            String kind = String.valueOf(c.getContentType()).toLowerCase(java.util.Locale.ROOT);
                            boolean text = kind.contains("text") || kind.contains("xml") || kind.contains("html")
                                    || kind.contains("mpegurl") || kind.contains("scpls");
                            if (c.getResponseCode() == 200 && text) {
                                InputStream in = c.getInputStream();
                                ByteArrayOutputStream got = new ByteArrayOutputStream();
                                byte[] some = new byte[16384];
                                for (int n; got.size() < 3000000 && (n = in.read(some)) > 0; ) got.write(some, 0, n);
                                answer = new JSONObject().put("url", c.getURL().toString()).put("text", got.toString("UTF-8")).toString();
                            }
                        } finally {
                            c.disconnect();
                        }
                    } catch (IOException | JSONException | RuntimeException trouble) {
                        // the game opens the site in the browser instead
                    }
                    final String call = "gotPage(" + JSONObject.quote(url) + "," + answer + ")";
                    runOnUiThread(new Runnable() {
                        @Override
                        public void run() {
                            if (web != null) web.evaluateJavascript(call.replace("\u2028", " ").replace("\u2029", " "), null);
                        }
                    });
                }
            }.start();
        }

        @JavascriptInterface
        public void turn(final String way) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    setRequestedOrientation("portrait".equals(way) ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
                            : "landscape".equals(way) ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                            : ActivityInfo.SCREEN_ORIENTATION_FULL_SENSOR);
                }
            });
        }
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != SONGS || waiting == null) return;
        Uri[] songs = null;
        if (result == RESULT_OK && data != null) {
            ClipData many = data.getClipData();
            if (many != null) {
                songs = new Uri[many.getItemCount()];
                for (int i = 0; i < songs.length; i++) songs[i] = many.getItemAt(i).getUri();
            } else if (data.getData() != null) {
                songs = new Uri[] {data.getData()};
            }
        }
        waiting.onReceiveValue(songs);
        waiting = null;
    }

    private static String type(String path) {
        if (path.endsWith(".html")) return "text/html";
        if (path.endsWith(".js")) return "text/javascript";
        if (path.endsWith(".wasm")) return "application/wasm";
        if (path.endsWith(".json")) return "application/json";
        if (path.endsWith(".png")) return "image/png";
        if (path.endsWith(".webp")) return "image/webp";
        if (path.endsWith(".jpg")) return "image/jpeg";
        if (path.endsWith(".mp4")) return "video/mp4";
        if (path.endsWith(".ogg")) return "audio/ogg";
        if (path.endsWith(".ttf")) return "font/ttf";
        if (path.endsWith(".py")) return "text/plain";
        return "application/octet-stream";
    }

    @Override
    public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) {
            web.setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
    }

    // ---- game controllers, remotes and keyboards: each button is passed on by name
    private String leaning = "";

    private static String button(int code) {
        switch (code) {
            case KeyEvent.KEYCODE_BUTTON_A: case KeyEvent.KEYCODE_DPAD_CENTER: case KeyEvent.KEYCODE_ENTER: return "a";
            case KeyEvent.KEYCODE_BUTTON_B: return "b";
            case KeyEvent.KEYCODE_BUTTON_X: return "x";
            case KeyEvent.KEYCODE_BUTTON_Y: return "y";
            case KeyEvent.KEYCODE_BUTTON_L1: return "lb";
            case KeyEvent.KEYCODE_BUTTON_R1: return "rb";
            case KeyEvent.KEYCODE_BUTTON_START: return "start";
            case KeyEvent.KEYCODE_BUTTON_SELECT: return "select";
            case KeyEvent.KEYCODE_DPAD_UP: return "up";
            case KeyEvent.KEYCODE_DPAD_DOWN: return "down";
            case KeyEvent.KEYCODE_DPAD_LEFT: return "left";
            case KeyEvent.KEYCODE_DPAD_RIGHT: return "right";
            default: return null;
        }
    }

    private void tell(String name, boolean down) {
        web.evaluateJavascript("window.riichiPad&&riichiPad('" + name + "'," + down + ")", null);
    }

    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        String name = button(e.getKeyCode());
        if (name == null) return super.dispatchKeyEvent(e);
        if (e.getAction() == KeyEvent.ACTION_DOWN && e.getRepeatCount() == 0) tell(name, true);
        if (e.getAction() == KeyEvent.ACTION_UP) tell(name, false);
        return true;
    }

    @Override
    public boolean dispatchGenericMotionEvent(MotionEvent e) {
        if ((e.getSource() & InputDevice.SOURCE_JOYSTICK) != InputDevice.SOURCE_JOYSTICK) {
            return super.dispatchGenericMotionEvent(e);
        }
        float x = e.getAxisValue(MotionEvent.AXIS_HAT_X), y = e.getAxisValue(MotionEvent.AXIS_HAT_Y);
        if (x == 0 && y == 0) {
            x = e.getAxisValue(MotionEvent.AXIS_X);
            y = e.getAxisValue(MotionEvent.AXIS_Y);
        }
        String way = "";
        if (Math.max(Math.abs(x), Math.abs(y)) > .55f) {
            way = Math.abs(x) > Math.abs(y) ? (x < 0 ? "left" : "right") : (y < 0 ? "up" : "down");
        }
        if (!way.equals(leaning)) {
            if (!leaning.isEmpty()) tell(leaning, false);
            if (!way.isEmpty()) tell(way, true);
            leaning = way;
        }
        return true;
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("goBack()", new ValueCallback<String>() {
            @Override
            public void onReceiveValue(String handled) {
                if (!"true".equals(handled)) finish();
            }
        });
    }

    @Override
    protected void onPause() {
        super.onPause();
        web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }
}
