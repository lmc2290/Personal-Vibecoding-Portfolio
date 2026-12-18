using System;
using System.IO;
using System.Linq;
using CardboardLoader = Google.XR.Cardboard.XRLoader;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEditor.XR.Management;
using UnityEditor.XR.Management.Metadata;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.XR;
using UnityEngine.Rendering;
using UnityEngine.XR.Management;

public static class BirthdayVrBuild
{
    const string ScenePath = "Assets/CHU/Birthday.unity";
    const string SettingsPath = "Assets/CHU/CardboardProviders.asset";
    const BuildTargetGroup Android = BuildTargetGroup.Android;

    [MenuItem("CHU/Configure Cardboard VR")]
    public static void Configure()
    {
        if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
            return;

        var scene = EditorSceneManager.OpenScene(ScenePath);
        var camera = Camera.main;
        if (camera == null || GameObject.Find("Birthday Room/Portrait") == null ||
            GameObject.Find("Birthday Room/CHU") == null)
            throw new BuildFailedException("Birthday scene is missing its camera, portrait or name.");

        var rig = GameObject.Find("Cardboard Player");
        if (rig == null)
        {
            rig = new GameObject("Cardboard Player");
            rig.transform.SetPositionAndRotation(camera.transform.position, camera.transform.rotation);
            camera.transform.SetParent(rig.transform, true);
        }

        var tracking = camera.GetComponent<TrackedPoseDriver>() ??
                       camera.gameObject.AddComponent<TrackedPoseDriver>();
        tracking.trackingType = TrackedPoseDriver.TrackingType.RotationOnly;
        tracking.updateType = TrackedPoseDriver.UpdateType.UpdateAndBeforeRender;
        tracking.rotationInput = new InputActionProperty(
            new InputAction("Head rotation", InputActionType.Value, "<XRHMD>/centerEyeRotation"));
        if (!rig.TryGetComponent<ViewerControls>(out _))
            rig.AddComponent<ViewerControls>();

        var key = XRGeneralSettings.k_SettingsKey;
        if (!EditorBuildSettings.TryGetConfigObject<XRGeneralSettingsPerBuildTarget>(key, out var targets) ||
            targets == null)
        {
            targets = AssetDatabase.LoadAssetAtPath<XRGeneralSettingsPerBuildTarget>(SettingsPath);
            if (targets == null)
            {
                targets = ScriptableObject.CreateInstance<XRGeneralSettingsPerBuildTarget>();
                AssetDatabase.CreateAsset(targets, SettingsPath);
            }
            EditorBuildSettings.AddConfigObject(key, targets, true);
        }
        if (!targets.HasSettingsForBuildTarget(Android))
            targets.CreateDefaultSettingsForBuildTarget(Android);
        if (!targets.HasManagerSettingsForBuildTarget(Android))
            targets.CreateDefaultManagerSettingsForBuildTarget(Android);

        var settings = targets.SettingsForBuildTarget(Android);
        var manager = targets.ManagerSettingsForBuildTarget(Android);
        if (!manager.activeLoaders.Any(loader => loader is CardboardLoader))
            XRPackageMetadataStore.AssignLoader(manager, typeof(CardboardLoader).FullName, Android);
        if (!manager.activeLoaders.Any(loader => loader is CardboardLoader))
            throw new BuildFailedException("Could not assign the Google Cardboard XR Loader.");
        settings.InitManagerOnStart = true;
        EditorUtility.SetDirty(settings);
        EditorUtility.SetDirty(manager);
        EditorUtility.SetDirty(targets);

        PlayerSettings.productName = "CHU Birthday VR";
        PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.chu.birthdayvr");
        PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
        PlayerSettings.Android.applicationEntry = AndroidApplicationEntry.Activity;
        PlayerSettings.Android.optimizedFramePacing = false;
        PlayerSettings.Android.forceInternetPermission = true;
        PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
        PlayerSettings.Android.targetSdkVersion = (AndroidSdkVersions)36;
        PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
        PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
        PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
        PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.OpenGLES3 });

        EditorSceneManager.MarkSceneDirty(scene);
        if (!EditorSceneManager.SaveScene(scene))
            throw new BuildFailedException("Could not save Birthday.unity.");
        AssetDatabase.SaveAssets();
        Debug.Log("CHU Cardboard configured: Birthday scene and Android XR Loader.");
    }

    [MenuItem("CHU/Build Android APK")]
    public static void Build()
    {
        if (!BuildPipeline.IsBuildTargetSupported(Android, BuildTarget.Android))
            throw new BuildFailedException("Install Android Build Support, SDK, NDK and OpenJDK in Unity Hub.");
        if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.Android)
            throw new BuildFailedException("Switch the active platform to Android in File > Build Profiles.");
        EditorUserBuildSettings.buildAppBundle = false;
        EditorUserBuildSettings.exportAsGoogleAndroidProject = false;
        const string output = "Build/CHU-Birthday.apk";
        Directory.CreateDirectory(Path.GetDirectoryName(output));
        var result = BuildPipeline.BuildPlayer(new[] { ScenePath }, output, BuildTarget.Android, BuildOptions.None);
        if (result.summary.result != BuildResult.Succeeded)
            throw new BuildFailedException("Android build failed. See the first error in the Unity log.");
        Debug.Log("CHU APK built: " + Path.GetFullPath(output));
    }
}


