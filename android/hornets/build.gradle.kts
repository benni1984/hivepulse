// The Asian Hornet Tracker: the hornet tab of HivePulse as an app of its own, for people who keep no
// bees and want no account. Everything it shows is :hornetkit; this module only starts it and
// supplies the network, the theme and the launcher entry.
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("com.google.dagger.hilt.android")
    id("com.google.devtools.ksp")
}

android {
    namespace  = "com.hivepulse.hornets"
    compileSdk = 36

    val baseUrl: String = (project.findProperty("BASE_URL") as? String)
        ?: "http://10.0.2.2:8000/api/v1/"
    val releaseBaseUrl = "https://hivepulse.multihead.de/api/v1/"

    val buildVersionCode: Int = (project.findProperty("VERSION_CODE") as? String)?.toIntOrNull() ?: 1
    val buildVersionName: String = (project.findProperty("VERSION_NAME") as? String) ?: "1.0.0"

    // The upload key never lives in this repository: the release workflow writes it from a secret and
    // points at it. Without it a release build is left unsigned, enough for CI to prove it compiles.
    val keystorePath: String? = (project.findProperty("KEYSTORE_FILE") as? String)
        ?: System.getenv("ANDROID_KEYSTORE_FILE")
    val keystoreFile = keystorePath?.let(::File)?.takeIf { it.isFile }

    defaultConfig {
        // Fixed for good once the app is on Play. The first scaffold used com.hornets.app.
        applicationId = "com.hivepulse.hornets"
        minSdk        = 26
        targetSdk     = 36
        versionCode   = buildVersionCode
        versionName   = buildVersionName
        buildConfigField("String", "BASE_URL", "\"$baseUrl\"")
    }

    if (keystoreFile != null) {
        signingConfigs {
            create("release") {
                storeFile = keystoreFile
                storePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("ANDROID_KEY_ALIAS")
                keyPassword = System.getenv("ANDROID_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            signingConfig = signingConfigs.findByName("release")
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            // A release talks to the real server whatever the developer's local default is.
            buildConfigField("String", "BASE_URL", "\"${(project.findProperty("BASE_URL") as? String) ?: releaseBaseUrl}\"")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    bundle { language { enableSplit = false } }
}

dependencies {
    implementation(project(":hornetkit"))
    implementation(platform("androidx.compose:compose-bom:2025.04.01"))

    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.activity:activity-compose:1.9.1")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.material3:material3")

    implementation("com.google.dagger:hilt-android:2.51.1")
    ksp("com.google.dagger:hilt-android-compiler:2.51.1")

    implementation("com.squareup.retrofit2:retrofit:2.11.0")
    implementation("com.squareup.retrofit2:converter-gson:2.11.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("com.google.code.gson:gson:2.11.0")

    testImplementation("junit:junit:4.13.2")
    testImplementation("com.squareup.okhttp3:mockwebserver:4.12.0")
}
