using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEditor.XR.ARCore;
using UnityEditor.XR.Management;
using UnityEngine;
using UnityEngine.XR.ARFoundation;

public static class BuildArCompatibility
{
    const string OriginalScene = "Assets/Scenes/CHU_AR.unity";
    const string CompatibilityScene = "Assets/Scenes/CHU_AR_Compatibility.unity";

    public static void Run()
    {
        var source = EditorSceneManager.OpenScene(OriginalScene);
        if (!EditorSceneManager.SaveScene(source, CompatibilityScene, true))
            throw new BuildFailedException("Cannot create compatibility scene.");
        var scene = EditorSceneManager.OpenScene(CompatibilityScene);

        var session = Object.FindObjectsByType<ARSession>(FindObjectsSortMode.None).Single();
        var origin = GameObject.Find("XR Origin (AR Rig)");
        if (!origin)
            throw new BuildFailedException("Cannot find the AR rig.");
        session.enabled = false;
        session.attemptUpdate = false;
        origin.SetActive(false);
        var startup = new GameObject("AR Startup Status").AddComponent<ArStartupStatus>();
        var serialized = new SerializedObject(startup);
        serialized.FindProperty("session").objectReferenceValue = session;
        serialized.FindProperty("arOrigin").objectReferenceValue = origin;
        serialized.ApplyModifiedPropertiesWithoutUndo();

        var settings = XRGeneralSettingsPerBuildTarget.XRGeneralSettingsForBuildTarget(BuildTargetGroup.Android);
        settings.InitManagerOnStart = false;
        EditorUtility.SetDirty(settings);
        var coreSettings = AssetDatabase.LoadAssetAtPath<ARCoreSettings>("Assets/XR/Settings/AR Core Settings.asset");
        coreSettings.requirement = ARCoreSettings.Requirement.Optional;
        coreSettings.depth = ARCoreSettings.Requirement.Optional;
        PlayerSettings.Android.applicationEntry = AndroidApplicationEntry.Activity;
        PlayerSettings.Android.bundleVersionCode = 2;
        PlayerSettings.bundleVersion = "1.0.1";
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
        AssetDatabase.SaveAssets();

        const string path = "Build/CHU-Birthday-AR-Compatibility.apk";
        Directory.CreateDirectory("Build");
        var report = BuildPipeline.BuildPlayer(new[] { CompatibilityScene }, path, BuildTarget.Android, BuildOptions.None);
        if (report.summary.result != BuildResult.Succeeded)
            throw new BuildFailedException("Android compatibility build failed.");
        Debug.Log("CHU compatibility APK built: " + Path.GetFullPath(path));
    }
}
