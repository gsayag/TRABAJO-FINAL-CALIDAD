import org.sonarqube.gradle.SonarExtension
import java.util.Properties

plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.compose) apply false
    id("org.sonarqube") version "7.6.0.18749"
}

val analysisTarget = Properties().apply {
    rootProject.file("quality/sonar-target.properties").inputStream().use { load(it) }
}
sonar {
    properties {
        property("sonar.projectKey", analysisTarget.getProperty("projectKey"))
        property("sonar.projectName", analysisTarget.getProperty("projectName"))
        property("sonar.projectVersion", providers.gradleProperty("analysisVersion")
            .getOrElse(analysisTarget.getProperty("projectVersion")))
        property("sonar.host.url", providers.environmentVariable("SONAR_HOST_URL").getOrElse("http://localhost:9000"))
        property("sonar.sourceEncoding", "UTF-8")
        property("sonar.gradle.scanAll", "false")
    }
}
project(":app") {
    extensions.configure<SonarExtension> {
        setAndroidVariant("debug")
        properties {
            property("sonar.coverage.jacoco.xmlReportPaths", layout.buildDirectory
                .file("reports/coverage/test/debug/report.xml").get().asFile.absolutePath)
            property("sonar.junit.reportPaths", layout.buildDirectory
                .dir("test-results/testDebugUnitTest").get().asFile.absolutePath)
        }
    }
}
