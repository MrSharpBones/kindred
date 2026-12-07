package io.github.mrsharpbones.kindred

import android.content.Context

/** The computer this phone paired with: where it was last seen, and how to trust it. */
data class Paired(
    val host: String,
    val port: Int,
    val token: String, // the pairing secret from the QR code
    val pin: String,   // SHA-256 of the computer's public key, from the QR code
    val id: String,    // tells this computer apart from another Kindred on the network
    val alt: String = "", // its Tailscale address (ts.net name or 100.x), for away from home
) {
    /** host:port as a URL authority, with brackets for an IPv6 address. */
    val authority: String get() = (if (':' in host) "[$host]" else host) + ":" + port
    val pageUrl: String get() = "https://$authority/?pair=$token"
}

class Store(context: Context) {
    private val prefs = context.getSharedPreferences("kindred", Context.MODE_PRIVATE)

    val paired: Paired?
        get() {
            val host = prefs.getString("host", null) ?: return null
            val token = prefs.getString("token", null) ?: return null
            val pin = prefs.getString("pin", null) ?: return null
            val id = prefs.getString("id", null) ?: return null
            return Paired(host, prefs.getInt("port", DEFAULT_PORT), token, pin, id, prefs.getString("alt", "") ?: "")
        }

    fun save(p: Paired) {
        prefs.edit()
            .putString("host", p.host).putInt("port", p.port).putString("token", p.token)
            .putString("pin", p.pin).putString("id", p.id).putString("alt", p.alt)
            .apply()
    }

    fun clear() = prefs.edit().clear().apply()

    companion object {
        const val DEFAULT_PORT = 8766
    }
}
