plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// The version comes from android/VERSION, so a release tag and the app agree.
val appVersion = rootProject.file("VERSION").readText().trim()
val (major, minor, patch) = appVersion.split(".").map { it.toInt() }

android {
    namespace = "io.github.mrsharpbones.kindred"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.mrsharpbones.kindred"
        minSdk = 26
        targetSdk = 36
        versionCode = major * 10000 + minor * 100 + patch
        versionName = appVersion
    }

    // A release is signed with the key in the KINDRED_KEYSTORE* environment variables
    // (GitHub secrets in CI). Without them, the release build is left unsigned.
    val keystore = System.getenv("KINDRED_KEYSTORE")
    signingConfigs {
        if (keystore != null) {
            create("release") {
                storeFile = file(keystore)
                storePassword = System.getenv("KINDRED_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("KINDRED_KEY_ALIAS")
                keyPassword = System.getenv("KINDRED_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            if (keystore != null) signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    lint {
        abortOnError = false
    }
}

dependencies {
    // Google's QR scanner: it runs in Play services, so the app needs no camera permission.
    implementation("com.google.android.gms:play-services-code-scanner:16.1.0")
}
