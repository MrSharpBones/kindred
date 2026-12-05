package io.github.mrsharpbones.kindred

import android.content.Context
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.os.Handler
import android.os.Looper

/**
 * Looks for Kindred on the Wi-Fi: the computer announces itself as _kindred._tcp
 * (mDNS / DNS-SD) while the phone companion is on. Reports each one found with its
 * address and id, on the main thread.
 */
class Finder(context: Context, private val onFound: (host: String, port: Int, id: String) -> Unit) {
    private val nsd = context.getSystemService(NsdManager::class.java)
    private val main = Handler(Looper.getMainLooper())
    private val waiting = ArrayDeque<NsdServiceInfo>()
    private var resolving = false
    private var running = false

    private val discovery = object : NsdManager.DiscoveryListener {
        override fun onDiscoveryStarted(serviceType: String) {}
        override fun onDiscoveryStopped(serviceType: String) {}
        override fun onStartDiscoveryFailed(serviceType: String, errorCode: Int) {
            main.post { running = false }
        }
        override fun onStopDiscoveryFailed(serviceType: String, errorCode: Int) {}
        override fun onServiceLost(service: NsdServiceInfo) {}
        override fun onServiceFound(service: NsdServiceInfo) {
            main.post {
                waiting.addLast(service)
                resolveNext()
            }
        }
    }

    fun start() {
        if (running) return
        running = true
        try {
            nsd.discoverServices(SERVICE, NsdManager.PROTOCOL_DNS_SD, discovery)
        } catch (e: Exception) {
            running = false
        }
    }

    fun stop() {
        if (!running) return
        running = false
        waiting.clear()
        try {
            nsd.stopServiceDiscovery(discovery)
        } catch (e: Exception) {
            // already stopped
        }
    }

    // NsdManager resolves one service at a time.
    @Suppress("DEPRECATION")
    private fun resolveNext() {
        if (resolving || !running) return
        val next = waiting.removeFirstOrNull() ?: return
        resolving = true
        nsd.resolveService(next, object : NsdManager.ResolveListener {
            override fun onResolveFailed(info: NsdServiceInfo, errorCode: Int) {
                main.post { resolving = false; resolveNext() }
            }

            override fun onServiceResolved(info: NsdServiceInfo) {
                val host = info.host?.hostAddress
                val id = info.attributes["id"]?.let { String(it) }
                main.post {
                    resolving = false
                    if (running && host != null && id != null) onFound(host, info.port, id)
                    resolveNext()
                }
            }
        })
    }

    companion object {
        const val SERVICE = "_kindred._tcp"
    }
}
