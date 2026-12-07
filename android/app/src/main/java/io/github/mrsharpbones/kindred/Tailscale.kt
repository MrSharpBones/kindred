package io.github.mrsharpbones.kindred

import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.net.Uri

/**
 * Tailscale lets the phone reach the computer away from home: a free app that links
 * your own devices privately. Kindred only points to it; it doesn't set it up itself.
 */
class Tailscale(private val activity: Activity) {
    private val connectivity = activity.getSystemService(ConnectivityManager::class.java)

    val installed: Boolean = try {
        activity.packageManager.getPackageInfo(PACKAGE, 0)
        true
    } catch (e: PackageManager.NameNotFoundException) {
        false
    }

    /** A VPN is on: with Tailscale installed, most likely Tailscale itself. */
    @Suppress("DEPRECATION")
    val vpnOn: Boolean
        get() = connectivity.allNetworks.any {
            connectivity.getNetworkCapabilities(it)?.hasTransport(NetworkCapabilities.TRANSPORT_VPN) == true
        }

    /** On Wi-Fi (or a cable): perhaps at home. Otherwise surely away. */
    @Suppress("DEPRECATION")
    val onWifi: Boolean
        get() = connectivity.allNetworks.any {
            val caps = connectivity.getNetworkCapabilities(it)
            caps != null && (caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) ||
                caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET))
        }

    fun open() {
        val launch = activity.packageManager.getLaunchIntentForPackage(PACKAGE) ?: return getIt()
        activity.startActivity(launch)
    }

    /** Tailscale's page in the Play Store (or on the web, without the Play Store). */
    fun getIt() {
        try {
            activity.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$PACKAGE")))
        } catch (e: ActivityNotFoundException) {
            try {
                activity.startActivity(Intent(Intent.ACTION_VIEW,
                    Uri.parse("https://play.google.com/store/apps/details?id=$PACKAGE")))
            } catch (e2: ActivityNotFoundException) {
                // nothing can open it
            }
        }
    }

    companion object {
        const val PACKAGE = "com.tailscale.ipn"
    }
}
