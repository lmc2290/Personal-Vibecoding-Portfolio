using System.Collections;
using UnityEngine;
using UnityEngine.XR.ARFoundation;
using UnityEngine.XR.Management;

public sealed class ArStartupStatus : MonoBehaviour
{
    [SerializeField] ARSession session;
    [SerializeField] GameObject arOrigin;
    string message = "Opening CHU Birthday AR...";

    IEnumerator Start()
    {
        yield return new WaitForSecondsRealtime(1f);
        message = "Loading ARCore...";
        Debug.Log("CHU AR startup: loading ARCore");
        yield return null;

        var manager = XRGeneralSettings.Instance?.Manager;
        if (manager == null)
        {
            message = "ARCore configuration is missing.";
            yield break;
        }

        if (manager.activeLoader == null)
            yield return manager.InitializeLoader();
        if (manager.activeLoader == null)
        {
            message = "ARCore could not start on this device.";
            Debug.LogError("CHU AR startup: no active XR loader");
            yield break;
        }

        message = "Checking AR support on this phone...";
        Debug.Log("CHU AR startup: checking availability");
        var check = StartCoroutine(ARSession.CheckAvailability());
        var deadline = Time.realtimeSinceStartup + 20f;
        while (ARSession.state <= ARSessionState.CheckingAvailability && Time.realtimeSinceStartup < deadline)
            yield return null;

        switch (ARSession.state)
        {
            case ARSessionState.NeedsInstall:
                message = "Update or install Google Play Services for AR, then reopen this app.";
                break;
            case ARSessionState.Unsupported:
                message = "ARCore reports that this phone or its installed AR service is unsupported.";
                break;
            case ARSessionState.Ready:
                message = "Starting the camera...";
                Debug.Log("CHU AR startup: device ready");
                yield return null;
                manager.StartSubsystems();
                arOrigin.SetActive(true);
                session.enabled = true;
                var trackingDeadline = Time.realtimeSinceStartup + 15f;
                while (ARSession.state != ARSessionState.SessionTracking &&
                       Time.realtimeSinceStartup < trackingDeadline)
                    yield return null;
                message = ARSession.state == ARSessionState.SessionTracking
                    ? null : "AR is waiting for camera tracking. Allow camera access and aim at a bright surface.";
                break;
            default:
                StopCoroutine(check);
                message = "The ARCore check did not finish. Reopen the app and verify the installed AR service.";
                break;
        }
        Debug.Log("CHU AR startup state: " + ARSession.state);
    }

    void OnGUI()
    {
        if (message == null)
            return;
        if (ARSession.state == ARSessionState.SessionTracking)
        {
            message = null;
            return;
        }
        float width = Screen.width * 0.88f;
        float height = Screen.height * 0.18f;
        var box = new Rect(Screen.width * 0.06f, Screen.height * 0.07f, width, height);
        var style = new GUIStyle(GUI.skin.label)
        {
            alignment = TextAnchor.MiddleCenter,
            wordWrap = true,
            fontSize = Mathf.Clamp(Mathf.RoundToInt(Screen.width * 0.035f), 14, 42),
            normal = { textColor = Color.white }
        };
        GUI.DrawTexture(box, Texture2D.blackTexture);
        GUI.Label(new Rect(box.x + 12, box.y, box.width - 24, box.height), message, style);
    }
}
