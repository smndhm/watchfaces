// A Watch Face Format watch face: resources only, no code.
plugins {
    id("com.android.application") version "9.5.3"
}

// The version is package.json's, which Changesets bumps: major.minor.patch
// gives the versionCode, major * 1000000 + minor * 1000 + patch, which grows
// with each version as Google Play requires.
@Suppress("UNCHECKED_CAST")
val appVersion = (groovy.json.JsonSlurper().parse(file("package.json")) as Map<String, Any>)["version"] as String
val appVersionCode = appVersion.split(".").map(String::toInt).let { (major, minor, patch) ->
    major * 1_000_000 + minor * 1_000 + patch
}

android {
    enableKotlin = false
    namespace = "io.github.smndhm.lslt"
    compileSdk = 35

    defaultConfig {
        applicationId = "io.github.smndhm.lslt"
        minSdk = 33
        targetSdk = 35
        versionCode = appVersionCode
        versionName = appVersion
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
