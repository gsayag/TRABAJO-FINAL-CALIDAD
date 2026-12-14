import org.gradle.testing.jacoco.tasks.JacocoReport

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
}

// No jacoco plugin on Test: AGP already instruments unit and Android tests.
val coverageReportTools by configurations.creating
dependencies { coverageReportTools("org.jacoco:org.jacoco.ant:0.8.16") }
tasks.register<JacocoReport>("fugaCombinedDebugCoverage") {
    group = "verification"
    description = "Merge real debug unit and device JaCoCo execution data without source exclusions."
    dependsOn("testDebugUnitTest")
    jacocoClasspath = coverageReportTools
    val unitData = fileTree(layout.buildDirectory.dir("outputs/unit_test_code_coverage/debugUnitTest")) { include("**/*.exec") }
    val deviceData = fileTree(layout.buildDirectory.dir("outputs/code_coverage/debugAndroidTest")) { include("**/*.ec") }
    executionData.from(unitData, deviceData)
    classDirectories.from(
        fileTree(layout.buildDirectory.dir("intermediates/built_in_kotlinc/debug/compileDebugKotlin/classes")),
        fileTree(layout.buildDirectory.dir("intermediates/javac/debug/compileDebugJavaWithJavac/classes")))
    sourceDirectories.from(files("src/main/java"))
    reports {
        xml.required = true
        html.required = true
        xml.outputLocation = layout.buildDirectory.file("reports/coverage/combined/debug/report.xml")
        html.outputLocation = layout.buildDirectory.dir("reports/coverage/combined/debug/html")
    }
    doFirst {
        require(unitData.files.any { it.length() > 0 }) { "Missing unit execution data" }
        require(deviceData.files.any { it.length() > 0 }) { "Missing Android execution data; run instrumented tests first" }
    }
}

android {
    namespace = "com.example.myapplication"
    compileSdk {
        version = release(37)
    }

    defaultConfig {
        applicationId = "com.example.myapplication"
        minSdk = 26
        targetSdk = 37
        versionCode = 1
        versionName = "1.0"

        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }

    testCoverage { jacocoVersion = "0.8.16" }
    // Use AGP's --no-window-animation for CLI instrumentation; keep test timeouts/assertions intact.
    testOptions { animationsDisabled = true }

    buildTypes {
        debug {
            enableUnitTestCoverage = true
            enableAndroidTestCoverage = true
        }
        release {
            // Supported AGP DSL also understood by the security analyzer (S7204).
            // Keep full-app R8 optimization and explicit release obfuscation enabled.
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_11
        targetCompatibility = JavaVersion.VERSION_11
    }
    buildFeatures {
        compose = true
    }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.graphics)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.lifecycle.runtime.ktx)
    testImplementation(libs.junit)
    // JVM implementation only for repository tests; the Android app keeps platform org.json.
    testImplementation(libs.json.jvm.test)
    androidTestImplementation(platform(libs.androidx.compose.bom))
    androidTestImplementation(libs.androidx.compose.ui.test.junit4)
    androidTestImplementation(libs.androidx.espresso.core)
    androidTestImplementation(libs.androidx.junit)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
    debugImplementation(libs.androidx.compose.ui.tooling)
}
