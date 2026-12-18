#if UNITY_ANDROID
using UnityEditor.Android;
using System.IO;

// Apply Google's Cardboard dependencies to Unity's generated Android project.
public class CardboardGradle : IPostGenerateGradleAndroidProject
{
    public int callbackOrder => 100;

    public void OnPostGenerateGradleAndroidProject(string library)
    {
        string gradle = Path.Combine(library, "build.gradle");
        if (!File.ReadAllText(gradle).Contains("// CHU Cardboard"))
            File.AppendAllText(gradle, @"
// CHU Cardboard
dependencies {
    implementation 'androidx.appcompat:appcompat:1.6.1'
    implementation 'com.google.android.gms:play-services-vision:20.1.3'
    implementation 'com.google.android.material:material:1.12.0'
    implementation 'com.google.protobuf:protobuf-javalite:3.19.4'
}
");
        string properties = Path.Combine(library, "..", "gradle.properties");
        if (!File.Exists(properties) || !File.ReadAllText(properties).Contains("# CHU Cardboard"))
            File.AppendAllText(properties, "\n# CHU Cardboard\nandroid.useAndroidX=true\nandroid.enableJetifier=true\n");
    }
}
#endif
