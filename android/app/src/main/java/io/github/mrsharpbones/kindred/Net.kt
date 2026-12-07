package io.github.mrsharpbones.kindred

import android.net.http.SslCertificate
import android.os.Build
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.net.URL
import java.security.MessageDigest
import java.security.cert.CertificateException
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.SSLContext
import javax.net.ssl.X509TrustManager

/**
 * Kindred makes its own certificate on the computer, which no public authority vouches
 * for. The app trusts it because the QR code told it the exact key to expect: the
 * SHA-256 of the certificate's public key (the same hash Kindred's companion.key_pin()
 * computes). Any other key, from any other machine, is refused.
 */
object Pin {
    fun of(cert: X509Certificate): String =
        MessageDigest.getInstance("SHA-256").digest(cert.publicKey.encoded)
            .joinToString("") { "%02x".format(it) }

    fun matches(cert: X509Certificate?, pin: String): Boolean =
        cert != null && MessageDigest.isEqual(of(cert).toByteArray(), pin.lowercase().toByteArray())

    /** The X.509 certificate behind a WebView SSL error. */
    fun x509(cert: SslCertificate?): X509Certificate? {
        if (cert == null) return null
        if (Build.VERSION.SDK_INT >= 29) return cert.x509Certificate
        val bytes = SslCertificate.saveState(cert).getByteArray("x509-certificate") ?: return null
        return try {
            CertificateFactory.getInstance("X.509")
                .generateCertificate(ByteArrayInputStream(bytes)) as X509Certificate
        } catch (e: Exception) {
            null
        }
    }
}

/** Accepts only a server whose key matches the pin. */
private class PinnedTrust(private val pin: String) : X509TrustManager {
    override fun checkServerTrusted(chain: Array<out X509Certificate>?, authType: String?) {
        if (chain.isNullOrEmpty() || !Pin.matches(chain[0], pin)) {
            throw CertificateException("Not the paired computer's key")
        }
    }

    override fun checkClientTrusted(chain: Array<out X509Certificate>?, authType: String?) {
        throw CertificateException("Not used")
    }

    override fun getAcceptedIssuers(): Array<X509Certificate> = arrayOf()
}

data class Hello(val id: String, val name: String, val alt: String?)

object Net {
    /**
     * Asks a computer whether it's Kindred, and which one. Blocking: call it off the
     * main thread. Returns null if it can't be reached or isn't the pinned computer.
     */
    fun hello(host: String, port: Int, pin: String, token: String? = null, timeoutMs: Int = 2500): Hello? {
        return ask(host, port, pin, token, timeoutMs, pinned = true)
            // A ts.net name may have a publicly trusted certificate from Tailscale (when the
            // computer turned that on), so it isn't the pinned key: then the system's own
            // checks apply, and the id in the answer still has to match.
            ?: if (host.endsWith(".ts.net")) ask(host, port, pin, token, timeoutMs, pinned = false) else null
    }

    private fun ask(host: String, port: Int, pin: String, token: String?, timeoutMs: Int, pinned: Boolean): Hello? {
        val authority = (if (':' in host) "[$host]" else host) + ":" + port
        return try {
            val conn = URL("https://$authority/api/companion/hello").openConnection() as HttpsURLConnection
            if (pinned) {
                val tls = SSLContext.getInstance("TLS").apply {
                    init(null, arrayOf(PinnedTrust(pin)), null)
                }
                conn.sslSocketFactory = tls.socketFactory
                // The key pin identifies the computer; its address in the certificate may be old.
                conn.hostnameVerifier = javax.net.ssl.HostnameVerifier { _, _ -> true }
            }
            // A paired app proves it, and gets the computer's Tailscale address back.
            if (token != null) conn.setRequestProperty("X-Kindred-Pair", token)
            conn.connectTimeout = timeoutMs
            conn.readTimeout = timeoutMs
            try {
                if (conn.responseCode != 200) return null
                val json = JSONObject(conn.inputStream.bufferedReader().use { it.readText() })
                if (json.optString("app") != "kindred") return null
                Hello(json.optString("id"), json.optString("name"),
                    if (json.has("alt")) json.optString("alt") else null)
            } finally {
                conn.disconnect()
            }
        } catch (e: Exception) {
            null
        }
    }
}
