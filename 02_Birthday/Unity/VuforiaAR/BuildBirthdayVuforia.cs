using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

public static class BuildBirthdayVuforia
{
    const string AssetFolder = "Assets/CHU/";
    const string ScenePath = "Assets/Scenes/CHU_Birthday_Vuforia.unity";

    public static void Run()
    {
        PrepareScene();
        ConfigureAndroid();
        Directory.CreateDirectory("Build");
        var report = BuildPipeline.BuildPlayer(new[] { ScenePath },
            "Build/CHU-Birthday-Vuforia-1.0.1.apk", BuildTarget.Android, BuildOptions.None);
        if (report.summary.result != BuildResult.Succeeded)
            throw new BuildFailedException("CHU Android build did not succeed.");
    }

    static void PrepareScene()
    {
        var scene = EditorSceneManager.OpenScene("Assets/Scenes/SampleScene.unity");
        var arCamera = scene.GetRootGameObjects().Single(obj => obj.name == "ARCamera");
        foreach (var root in scene.GetRootGameObjects())
        {
            if (root != arCamera && root.GetComponent<Camera>())
                root.SetActive(false);
        }

        arCamera.GetComponent<Camera>().nearClipPlane = 0.015f;
        var artwork = CreateArtwork();
        var tracking = arCamera.AddComponent<BirthdayImageTracking>();
        var settings = new SerializedObject(tracking);
        settings.FindProperty("marker").objectReferenceValue = ImportMarker();
        settings.FindProperty("artwork").objectReferenceValue = artwork;
        settings.ApplyModifiedPropertiesWithoutUndo();
        artwork.SetActive(false);

        var configuration = AssetDatabase.LoadMainAssetAtPath("Assets/Resources/VuforiaConfiguration.asset");
        var vuforia = new SerializedObject(configuration);
        vuforia.FindProperty("deviceTracker.autoStartTracker").boolValue = false;
        vuforia.FindProperty("deviceTracker.arcoreRequirement").intValue = 0;
        vuforia.FindProperty("deviceTracker.autoImportArcore").boolValue = false;
        vuforia.ApplyModifiedPropertiesWithoutUndo();

        EditorSceneManager.MarkSceneDirty(scene);
        if (!EditorSceneManager.SaveScene(scene, ScenePath))
            throw new BuildFailedException("Unable to save the Vuforia scene.");
        AssetDatabase.SaveAssets();
    }

    static Texture2D ImportMarker()
    {
        const string path = AssetFolder + "CHU-AR-Target.png";
        var importer = (TextureImporter)AssetImporter.GetAtPath(path);
        importer.isReadable = true;
        importer.mipmapEnabled = false;
        importer.npotScale = TextureImporterNPOTScale.None;
        importer.textureCompression = TextureImporterCompression.Uncompressed;
        importer.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    static GameObject CreateArtwork()
    {
        var root = new GameObject("CHU Birthday");
        var artwork = new GameObject("Artwork");
        artwork.transform.SetParent(root.transform, false);
        artwork.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
        var material = AssetDatabase.LoadAssetAtPath<Material>(AssetFolder + "Colors.mat");
        var bounds = new Bounds();
        bool first = true;
        foreach (string name in new[] { "Portrait", "Cake", "CHU" })
        {
            var part = new GameObject(name);
            part.transform.SetParent(artwork.transform, false);
            part.AddComponent<MeshFilter>().sharedMesh =
                AssetDatabase.LoadAssetAtPath<Mesh>(AssetFolder + name + ".asset");
            var renderer = part.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = material;
            if (first)
                bounds = renderer.bounds;
            else
                bounds.Encapsulate(renderer.bounds);
            first = false;
        }

        float scale = 0.22f / bounds.size.y;
        artwork.transform.localScale = Vector3.one * scale;
        artwork.transform.localPosition =
            new Vector3(-bounds.center.x, -bounds.min.y, -bounds.center.z) * scale;
        return root;
    }

    static void ConfigureAndroid()
    {
        PlayerSettings.productName = "CHU Birthday Image AR";
        PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.chu.birthdayimagear");
        PlayerSettings.bundleVersion = "1.0.1";
        PlayerSettings.Android.bundleVersionCode = 2;
        PlayerSettings.Android.applicationEntry = AndroidApplicationEntry.Activity;
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel29;
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
        PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.OpenGLES3 });
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
        EditorUserBuildSettings.buildAppBundle = false;
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        AssetDatabase.SaveAssets();
    }
}
