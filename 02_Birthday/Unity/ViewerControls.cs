using UnityEngine;
using Google.XR.Cardboard;

// Head rotation is handled by the XR pose driver on the camera.
public class ViewerControls : MonoBehaviour
{
#if UNITY_ANDROID && !UNITY_EDITOR
    void Start()
    {
        Screen.sleepTimeout = SleepTimeout.NeverSleep;
        if (!Api.HasDeviceParams()) Api.ScanDeviceParams();
    }

    void Update()
    {
        if (Api.IsGearButtonPressed) Api.ScanDeviceParams();
        if (Api.IsCloseButtonPressed) Application.Quit();
        if (Api.IsTriggerHeldPressed) Api.Recenter();
        if (Api.HasNewDeviceParams()) Api.ReloadDeviceParams();
        Api.UpdateScreenParams();
    }
#endif
}
