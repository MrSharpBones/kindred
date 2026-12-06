package io.github.mrsharpbones.kindred

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.net.http.SslError
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.view.View
import android.view.WindowInsets
import android.view.WindowManager
import android.webkit.CookieManager
import android.webkit.PermissionRequest
import android.webkit.SslErrorHandler
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.EditText
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import android.window.OnBackInvokedDispatcher
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning
import java.util.concurrent.Executors

/**
 * The whole app: find the paired computer on the Wi-Fi, pair by scanning its QR code,
 * then show Kindred's own page from that computer in a WebView. The conversation is
 * the same page as in a browser; the app adds discovery, a trusted connection without
 * a warning, the microphone permission, and a screen that stays on.
 */
class MainActivity : Activity() {
    private lateinit var store: Store
    private val main = Handler(Looper.getMainLooper())
    private val io = Executors.newCachedThreadPool()
    private var finder: Finder? = null
    private var web: WebView? = null
    private var current: Paired? = null // the computer the WebView is showing
    private var pendingMic: PermissionRequest? = null
    private var attempt = 0 // bumped on every screen change, so stale callbacks do nothing
    private var onCantFind = false // retried when the app comes back to the front
    private var freshPage = false // Back shouldn't return to the blank page shown before it

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        store = Store(this)
        fitInsideSystemBars()
        if (Build.VERSION.SDK_INT >= 33) {
            onBackInvokedDispatcher.registerOnBackInvokedCallback(
                OnBackInvokedDispatcher.PRIORITY_DEFAULT) { goBack() }
        }
        start()
    }

    override fun onDestroy() {
        stopFinding()
        web?.destroy()
        io.shutdownNow()
        super.onDestroy()
    }

    @Deprecated("Used before Android 13")
    override fun onBackPressed() = goBack()

    private fun goBack() {
        val w = web
        if (w != null && w.canGoBack()) w.goBack() else finish()
    }

    // ── Finding the computer ────────────────────────────────────────────────────

    private fun start() {
        val p = store.paired ?: return showPairing(null)
        find(p)
    }

    /**
     * The last home address that worked first. Then, at the same time, a search of the
     * Wi-Fi (mDNS) and the computer's Tailscale address, for when the phone is away from
     * home: mDNS doesn't cross Tailscale, but the address does.
     */
    private fun find(p: Paired) {
        val my = newScreen()
        showFinding()
        io.execute {
            val ok = reach(p, p.host)
            main.post {
                if (my != attempt) return@post
                if (ok) openConversation(p, p.host) else search(p, my)
            }
        }
    }

    private fun search(p: Paired, my: Int) {
        stopFinding()
        val f = Finder(this) { host, port, id ->
            if (id == p.id && my == attempt) {
                io.execute {
                    val moved = p.copy(host = host, port = port)
                    val ok = reach(moved, host)
                    main.post {
                        if (ok && my == attempt) {
                            store.save(moved.copy(alt = store.paired?.alt ?: moved.alt))
                            openConversation(moved, host)
                        }
                    }
                }
            }
        }
        finder = f
        f.start()
        tryAlt(p, my)
        main.postDelayed({ if (my == attempt) showCantFind() }, SEARCH_MS)
    }

    private fun tryAlt(p: Paired, my: Int) {
        if (p.alt.isEmpty()) return
        io.execute {
            val ok = reach(p, p.alt)
            main.post { if (ok && my == attempt) openConversation(p, p.alt) }
        }
    }

    /**
     * Whether the paired computer answers at this address (blocking: off the main thread).
     * Its answer also carries its current Tailscale address, which is remembered.
     */
    private fun reach(p: Paired, host: String): Boolean {
        val hello = Net.hello(host, p.port, p.pin, p.token) ?: return false
        if (hello.id != p.id) return false
        val alt = hello.alt
        if (alt != null) {
            main.post {
                val saved = store.paired
                if (saved != null && saved.id == p.id && saved.alt != alt) store.save(saved.copy(alt = alt))
            }
        }
        return true
    }

    /** While "Can't find your computer" shows: try again quietly every few seconds. */
    private fun retryQuietly(my: Int) {
        main.postDelayed({
            if (my != attempt) return@postDelayed
            val p = store.paired ?: return@postDelayed
            io.execute {
                val home = reach(p, p.host)
                val via = if (home) p.host else if (p.alt.isNotEmpty() && reach(p, p.alt)) p.alt else null
                main.post {
                    if (my != attempt) return@post
                    if (via != null) openConversation(store.paired ?: p, via) else retryQuietly(my)
                }
            }
        }, RETRY_MS)
    }

    override fun onResume() {
        super.onResume()
        // Back from the Tailscale app, for example: try at once rather than wait.
        if (onCantFind) start()
    }

    private fun stopFinding() {
        finder?.stop()
        finder = null
    }

    /** Starts a new screen: earlier searches and timers stop counting. */
    private fun newScreen(): Int {
        stopFinding()
        onCantFind = false
        attempt++
        return attempt
    }

    // ── Screens ─────────────────────────────────────────────────────────────────

    private class Action(val label: Int, val run: () -> Unit)

    private fun screen(
        title: Int,
        message: CharSequence,
        busy: Boolean = false,
        primary: Action? = null,
        secondary: Action? = null,
        link: Action? = null,
        link2: Action? = null,
        link3: Action? = null,
    ) {
        closeConversation()
        setContentView(R.layout.screen)
        findViewById<TextView>(R.id.title).setText(title)
        findViewById<TextView>(R.id.message).text = message
        findViewById<ProgressBar>(R.id.progress).visibility = if (busy) View.VISIBLE else View.GONE
        for ((id, action) in listOf(R.id.primary to primary, R.id.secondary to secondary,
            R.id.link to link, R.id.link2 to link2, R.id.link3 to link3)) {
            val b = findViewById<Button>(id)
            if (action == null) {
                b.visibility = View.GONE
            } else {
                b.setText(action.label)
                b.setOnClickListener { action.run() }
            }
        }
    }

    private fun showFinding() =
        screen(R.string.finding_title, getString(R.string.finding_message), busy = true)

    private fun showPairing(note: Int?) {
        newScreen()
        val message = (note?.let { getString(it) + "\n\n" } ?: "") + getString(R.string.pair_message)
        screen(R.string.pair_title, message, primary = Action(R.string.pair_scan) { scan() })
    }

    private fun showCantFind() {
        val my = newScreen()
        val tailscale = Tailscale(this)
        // Away from home (not on Wi-Fi), Tailscale is the way in: say so first.
        val tsText = getString(if (tailscale.installed && tailscale.vpnOn) R.string.ts_on_unreachable else R.string.ts_away)
        val home = getString(R.string.cant_message)
        val message = if (tailscale.onWifi) "$home\n\n$tsText" else "$tsText\n\n$home"
        screen(
            R.string.cant_title, message,
            primary = Action(R.string.try_again) { start() },
            secondary = if (tailscale.installed) Action(R.string.ts_open) { tailscale.open() }
                        else Action(R.string.ts_get) { tailscale.getIt() },
            link = Action(R.string.scan_again) { scan() },
            link2 = Action(R.string.enter_address) { askAddress() },
            link3 = Action(R.string.forget) { forget() },
        )
        onCantFind = true
        retryQuietly(my)
    }

    // ── Pairing ─────────────────────────────────────────────────────────────────

    private fun scan() {
        val options = GmsBarcodeScannerOptions.Builder()
            .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
            .build()
        GmsBarcodeScanning.getClient(this, options).startScan()
            .addOnSuccessListener { code -> onCode(code.rawValue) }
            .addOnFailureListener { toast(R.string.scanner_missing) }
    }

    /** The QR code holds https://<ip>:<port>/?pair=<token>&kp=<key pin>&id=<computer id>. */
    private fun onCode(raw: String?) {
        val uri = raw?.let { Uri.parse(it) }
        val host = uri?.host
        val token = uri?.getQueryParameter("pair")
        if (uri == null || uri.scheme != "https" || host.isNullOrEmpty() || token.isNullOrEmpty()) {
            return toast(R.string.pair_not_kindred)
        }
        val pin = uri.getQueryParameter("kp")
        val id = uri.getQueryParameter("id")
        if (pin.isNullOrEmpty() || id.isNullOrEmpty()) return toast(R.string.pair_old_code)
        val port = if (uri.port > 0) uri.port else Store.DEFAULT_PORT
        val p = Paired(host, port, token, pin.lowercase(), id, uri.getQueryParameter("alt") ?: "")
        store.save(p)
        find(p)
    }

    private fun askAddress() {
        val p = store.paired ?: return showPairing(null)
        val input = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_URI
            setText(p.authority)
        }
        AlertDialog.Builder(this)
            .setTitle(R.string.address_title)
            .setMessage(R.string.address_message)
            .setView(input)
            .setPositiveButton(android.R.string.ok) { _, _ ->
                val text = input.text.toString().trim()
                val uri = Uri.parse(if ("://" in text) text else "https://$text")
                val host = uri.host
                if (!host.isNullOrEmpty()) {
                    val moved = p.copy(host = host, port = if (uri.port > 0) uri.port else p.port)
                    store.save(moved)
                    find(moved)
                }
            }
            .setNegativeButton(android.R.string.cancel, null)
            .show()
    }

    private fun forget() {
        AlertDialog.Builder(this)
            .setMessage(R.string.forget_ask)
            .setPositiveButton(R.string.forget) { _, _ ->
                store.clear()
                CookieManager.getInstance().removeAllCookies(null)
                showPairing(null)
            }
            .setNegativeButton(android.R.string.cancel, null)
            .show()
    }

    // ── The conversation ────────────────────────────────────────────────────────

    @SuppressLint("SetJavaScriptEnabled")
    private fun openConversation(paired: Paired, via: String) {
        newScreen()
        val p = paired.copy(host = via) // home address or Tailscale address; the pin is the same
        current = p
        val w = web ?: WebView(this).also { web = it; setUp(it) }
        setContentView(w)
        // The conversation is hands-free: the phone shouldn't lock while you're talking.
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        freshPage = true
        w.loadUrl(p.pageUrl)
    }

    private fun closeConversation() {
        window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        current = null
        pendingMic?.deny()
        pendingMic = null
        web?.let {
            it.stopLoading()
            it.loadUrl("about:blank")
        }
    }

    private fun isCurrent(uri: Uri?): Boolean {
        val p = current ?: return false
        if (uri == null || uri.scheme != "https") return false
        val port = if (uri.port > 0) uri.port else 443
        return uri.host?.trim('[', ']') == p.host && port == p.port
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun setUp(w: WebView) {
        w.setBackgroundColor(getColor(R.color.bg))
        w.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            mediaPlaybackRequiresUserGesture = false // replies play without a tap
            // Lets the page know it's in the app (the server reports it as in_app).
            userAgentString = "$userAgentString KindredApp/${BuildConfigVersion.name(this@MainActivity)}"
        }
        w.webViewClient = object : WebViewClient() {
            override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
                // Trusted only if it's the paired computer's exact key.
                val p = current
                if (p != null && isCurrent(Uri.parse(error.url)) && Pin.matches(Pin.x509(error.certificate), p.pin)) {
                    handler.proceed()
                } else {
                    handler.cancel()
                }
            }

            override fun onPageFinished(view: WebView, url: String?) {
                if (freshPage && url?.startsWith("https://") == true) {
                    freshPage = false
                    view.clearHistory()
                }
            }

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                if (isCurrent(request.url)) return false
                // Links elsewhere open in the phone's browser.
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, request.url))
                } catch (e: ActivityNotFoundException) {
                    // nothing to open it with
                }
                return true
            }

            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame && current != null) showCantFind()
            }

            override fun onReceivedHttpError(view: WebView, request: WebResourceRequest, response: WebResourceResponse) {
                // 403 on the page itself: the computer chose "Unpair phones".
                if (request.isForMainFrame && current != null && response.statusCode == 403) {
                    store.clear()
                    CookieManager.getInstance().removeAllCookies(null)
                    showPairing(R.string.pair_unpaired)
                }
            }
        }
        w.webChromeClient = object : WebChromeClient() {
            override fun onPermissionRequest(request: PermissionRequest) {
                main.post { onPagePermission(request) }
            }

            override fun onPermissionRequestCanceled(request: PermissionRequest) {
                if (pendingMic == request) pendingMic = null
            }
        }
    }

    /** The page asks for the microphone: the app asks Android once, then passes it on. */
    private fun onPagePermission(request: PermissionRequest) {
        val wantsMic = PermissionRequest.RESOURCE_AUDIO_CAPTURE in request.resources
        if (!isCurrent(request.origin) || !wantsMic) return request.deny()
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            request.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
        } else {
            pendingMic?.deny()
            pendingMic = request
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), MIC_REQUEST)
        }
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode != MIC_REQUEST) return
        val request = pendingMic ?: return
        pendingMic = null
        if (grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) {
            request.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
        } else {
            request.deny()
            toast(R.string.mic_denied)
        }
    }

    // ── Small things ────────────────────────────────────────────────────────────

    private fun toast(message: Int) = Toast.makeText(this, message, Toast.LENGTH_LONG).show()

    /** From Android 15, apps draw behind the status and navigation bars: keep clear of them. */
    private fun fitInsideSystemBars() {
        if (Build.VERSION.SDK_INT < 35) return
        findViewById<View>(android.R.id.content).setOnApplyWindowInsetsListener { v, insets ->
            val bars = insets.getInsets(WindowInsets.Type.systemBars() or
                WindowInsets.Type.displayCutout() or WindowInsets.Type.ime())
            v.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }
    }

    companion object {
        private const val SEARCH_MS = 10_000L
        private const val RETRY_MS = 8_000L
        private const val MIC_REQUEST = 1
    }
}

private object BuildConfigVersion {
    fun name(activity: Activity): String = try {
        activity.packageManager.getPackageInfo(activity.packageName, 0).versionName ?: "0"
    } catch (e: PackageManager.NameNotFoundException) {
        "0"
    }
}
