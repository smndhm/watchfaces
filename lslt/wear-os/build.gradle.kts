// A Watch Face Format watch face: resources only, no code.
plugins {
    id("com.android.application") version "9.0.0"
}

android {
    enableKotlin = false
    namespace = "io.github.smndhm.lslt"
    compileSdk = 35

    defaultConfig {
        applicationId = "io.github.smndhm.lslt"
        minSdk = 33
        targetSdk = 35
        versionCode = 1
        versionName = "1.0.0"
    }

    // The upload key for Google Play, from the environment (the workflow
    // reads it from the repository's secrets): never in the repository.
    val keystore = System.getenv("LSLT_KEYSTORE_FILE")
    signingConfigs {
        if (keystore != null) {
            create("upload") {
                storeFile = file(keystore)
                storePassword = System.getenv("LSLT_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("LSLT_KEY_ALIAS")
                keyPassword = System.getenv("LSLT_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        debug {
            isMinifyEnabled = true
        }
        release {
            isMinifyEnabled = true
            // Watch face resources are only referenced from XML: keep them all.
            isShrinkResources = false
            signingConfig = signingConfigs.getByName(if (keystore != null) "upload" else "debug")
        }
    }
}
