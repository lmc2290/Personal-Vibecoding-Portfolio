using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.XR.Interaction.Toolkit.Samples.StarterAssets;

public static class BuildChuAr
{
    const string SourceScene = "Assets/Scenes/SampleScene.unity";
    const string ArScene = "Assets/Scenes/CHU_AR.unity";
    const string AssetDirectory = "Assets/CHU/";
    const string PrefabPath = AssetDirectory + "CHU Birthday.prefab";

    public static void Run()
    {
        if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
            throw new BuildFailedException("Android must be the active build target.");

        var sample = EditorSceneManager.OpenScene(SourceScene);
        if (!EditorSceneManager.SaveScene(sample, ArScene, true))
            throw new BuildFailedException("Could not create the CHU AR scene.");

        var scene = EditorSceneManager.OpenScene(ArScene);
        var spawner = UnityEngine.Object.FindObjectsByType<ObjectSpawner>(FindObjectsSortMode.None).Single();
        var button = scene.GetRootGameObjects()
            .SelectMany(root => root.GetComponentsInChildren<Button>(true))
            .Single(item => item.name == "Button (Cube)");

        var prefab = CreatePrefab(spawner.objectPrefabs[0]);
        spawner.objectPrefabs[0] = prefab;
        spawner.spawnOptionIndex = 0;
        spawner.applyRandomAngleAtSpawn = false;
        EditorUtility.SetDirty(spawner);
        var icon = button.GetComponentsInChildren<Image>(true).FirstOrDefault(item => item.name == "ObjectIcon");
        if (icon != null)
        {
            icon.sprite = CreateIcon();
            icon.preserveAspect = true;
            EditorUtility.SetDirty(icon);
        }
        button.name = "Button (CHU Birthday)";

        EditorSceneManager.MarkSceneDirty(scene);
        if (!EditorSceneManager.SaveScene(scene))
            throw new BuildFailedException("Could not save the CHU AR scene.");

        EditorBuildSettings.scenes = new[]
        {
            new EditorBuildSettingsScene(ArScene, true),
            new EditorBuildSettingsScene(SourceScene, false)
        };
        PlayerSettings.productName = "CHU Birthday AR";
        PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Android, "com.chu.birthdayar");
        EditorUserBuildSettings.buildAppBundle = false;
        EditorUserBuildSettings.exportAsGoogleAndroidProject = false;
        AssetDatabase.SaveAssets();
        Verify();

        const string apk = "Build/CHU-Birthday-AR.apk";
        Directory.CreateDirectory("Build");
        var report = BuildPipeline.BuildPlayer(new[] { ArScene }, apk, BuildTarget.Android, BuildOptions.None);
        if (report.summary.result != BuildResult.Succeeded)
            throw new BuildFailedException("Android build failed. Check the build log.");
        Debug.Log("CHU AR APK built: " + Path.GetFullPath(apk));
    }

    static GameObject CreatePrefab(GameObject template)
    {
        var root = (GameObject)PrefabUtility.InstantiatePrefab(template);
        PrefabUtility.UnpackPrefabInstance(root, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
        root.name = "CHU Birthday";

        // Keep the template's grab and placement components and replace its demo cube.
        UnityEngine.Object.DestroyImmediate(root.transform.Find("Cube_COL").gameObject);
        UnityEngine.Object.DestroyImmediate(root.transform.Find("Visuals").gameObject);

        var artwork = new GameObject("Artwork").transform;
        artwork.SetParent(root.transform, false);
        artwork.localRotation = Quaternion.Euler(0, 180, 0);
        artwork.localScale = Vector3.one * 0.095f;

        var material = AssetDatabase.LoadAssetAtPath<Material>(AssetDirectory + "Colors.mat");
        if (!material)
            throw new BuildFailedException("Missing vertex-color material.");
        foreach (var name in new[] { "Portrait", "Cake", "CHU" })
        {
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(AssetDirectory + name + ".asset");
            if (!mesh || mesh.GetIndexCount(0) == 0)
                throw new BuildFailedException("Invalid model: " + name);
            var part = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            part.transform.SetParent(artwork, false);
            part.GetComponent<MeshFilter>().sharedMesh = mesh;
            part.GetComponent<MeshRenderer>().sharedMaterial = material;
        }

        var bounds = GetBounds(root);
        artwork.localPosition = new Vector3(-bounds.center.x, -bounds.min.y + 0.003f, -bounds.center.z);
        bounds = GetBounds(root);
        var collider = root.AddComponent<BoxCollider>();
        collider.center = bounds.center;
        collider.size = bounds.size;
        var result = PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
        UnityEngine.Object.DestroyImmediate(root);
        if (!result)
            throw new BuildFailedException("Could not save the CHU Birthday prefab.");
        return result;
    }

    static Bounds GetBounds(GameObject root)
    {
        var renderers = root.GetComponentsInChildren<MeshRenderer>();
        var combined = renderers[0].bounds;
        foreach (var renderer in renderers)
            combined.Encapsulate(renderer.bounds);
        return combined;
    }

    static Sprite CreateIcon()
    {
        const string path = AssetDirectory + "CHU Menu Icon.png";
        var letters = new[]
        {
            new[] {"111", "100", "100", "100", "111"},
            new[] {"101", "101", "111", "101", "101"},
            new[] {"101", "101", "101", "101", "111"}
        };
        var texture = new Texture2D(48, 24, TextureFormat.RGBA32, false);
        texture.SetPixels32(new Color32[48 * 24]);
        for (int letter = 0; letter < letters.Length; letter++)
        for (int row = 0; row < 5; row++)
        for (int col = 0; col < 3; col++)
        {
            if (letters[letter][row][col] != '1')
                continue;
            for (int x = 0; x < 3; x++)
            for (int y = 0; y < 3; y++)
                texture.SetPixel(7 + letter * 12 + col * 3 + x, 4 + (4 - row) * 3 + y, Color.white);
        }
        texture.Apply();
        File.WriteAllBytes(path, texture.EncodeToPNG());
        UnityEngine.Object.DestroyImmediate(texture);
        AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
        var importer = (TextureImporter)AssetImporter.GetAtPath(path);
        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Single;
        importer.mipmapEnabled = false;
        importer.filterMode = FilterMode.Point;
        importer.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Sprite>(path);
    }

    static void Verify()
    {
        EditorSceneManager.OpenScene(ArScene);
        var spawner = UnityEngine.Object.FindObjectsByType<ObjectSpawner>(FindObjectsSortMode.None).Single();
        var prefab = spawner.objectPrefabs[0];
        var meshes = prefab.GetComponentsInChildren<MeshFilter>();
        if (spawner.spawnOptionIndex != 0 || meshes.Length != 3 ||
            !meshes.Any(mesh => mesh.name == "Portrait") || !meshes.Any(mesh => mesh.name == "CHU"))
            throw new BuildFailedException("The AR spawner could not reload the birthday prefab.");
        if (Mathf.Abs(prefab.GetComponent<BoxCollider>().bounds.size.y) > 2)
            throw new BuildFailedException("Model scale is invalid.");
        Debug.Log("CHU AR verified: " + string.Join(", ", meshes.Select(mesh => mesh.name)));
    }
}
