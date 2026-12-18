using UnityEngine;
using UnityEngine.InputSystem;
using Vuforia;

public sealed class BirthdayImageTracking : MonoBehaviour
{
    [SerializeField] Texture2D marker;
    [SerializeField] GameObject artwork;
    [SerializeField, Min(0.01f)] float markerWidthMetres = 0.15f;

    VuforiaApplication application;
    ObserverBehaviour observer;
    string prompt = "Starting camera...";
    static readonly string[] CardModes = { "Upright card", "Flat card" };
    int cardMode;
    bool wasTracked;
    bool needsAlignment;

    void Awake()
    {
        artwork.SetActive(false);
        application = VuforiaApplication.Instance;
        application.OnVuforiaStarted += StartImageTracking;
    }

    void StartImageTracking()
    {
        if (observer != null)
            return;

        observer = VuforiaBehaviour.Instance.ObserverFactory.CreateImageTarget(
            marker, markerWidthMetres, "CHU Birthday Card");
        if (observer == null)
        {
            prompt = "The CHU tracking image could not be loaded.";
            return;
        }

        artwork.transform.SetParent(observer.transform, false);
        observer.OnTargetStatusChanged += ShowTrackedArtwork;
        ShowTrackedArtwork(observer, observer.TargetStatus);
    }

    void ShowTrackedArtwork(ObserverBehaviour target, TargetStatus status)
    {
        bool tracked = status.Status == Status.TRACKED;
        if (!tracked)
        {
            artwork.SetActive(false);
            prompt = "Point the camera at the CHU birthday card";
        }
        needsAlignment = tracked && (!wasTracked || needsAlignment);
        wasTracked = tracked;
    }

    void LateUpdate()
    {
        ReadCardMode();
        if (!needsAlignment || observer == null)
            return;

        // Use the card and camera poses after Vuforia has updated them for this frame.
        AlignArtwork(observer.transform);
        artwork.SetActive(true);
        prompt = null;
        needsAlignment = false;
    }

    void ReadCardMode()
    {
        var pointer = Pointer.current;
        if (pointer == null || !pointer.press.wasPressedThisFrame)
            return;

        var menu = CardMenu(Screen.safeArea);
        Vector2 point = pointer.position.ReadValue();
        point.y = Screen.height - point.y;
        if (!menu.Contains(point))
            return;

        int selected = point.x < menu.center.x ? 0 : 1;
        if (selected == cardMode)
            return;
        cardMode = selected;
        needsAlignment = wasTracked;
    }

    void AlignArtwork(Transform card)
    {
        Vector3 viewer = transform.position - card.position;
        Vector3 normal = card.up;
        if (Vector3.Dot(normal, viewer) < 0f)
            normal = -normal;

        Vector3 screenUp = Vector3.ProjectOnPlane(transform.up, normal);
        if (screenUp.sqrMagnitude < 0.01f)
            screenUp = card.forward;

        if (cardMode == 0)
        {
            Vector3 up = screenUp.normalized;
            artwork.transform.SetPositionAndRotation(
                card.position + normal * 0.04f - up * 0.075f,
                Quaternion.LookRotation(normal, up));
            artwork.transform.localScale = Vector3.one * 0.8f;
            return;
        }

        Vector3 facing = Vector3.ProjectOnPlane(viewer, normal);
        if (facing.sqrMagnitude < 0.0025f)
            facing = -screenUp;
        artwork.transform.SetPositionAndRotation(
            card.position + normal * 0.003f, Quaternion.LookRotation(facing, normal));
        artwork.transform.localScale = Vector3.one;
    }

    void OnDestroy()
    {
        if (application != null)
            application.OnVuforiaStarted -= StartImageTracking;
        if (observer != null)
            observer.OnTargetStatusChanged -= ShowTrackedArtwork;
    }

    void OnGUI()
    {
        var safeArea = Screen.safeArea;
        int fontSize = Mathf.Max(14, Mathf.RoundToInt(safeArea.width * 0.037f));
        var buttonStyle = new GUIStyle(GUI.skin.button) { fontSize = fontSize };
        GUI.Toolbar(CardMenu(safeArea), cardMode, CardModes, buttonStyle);

        if (prompt == null)
            return;

        var bar = new Rect(safeArea.x + safeArea.width * 0.05f,
            Screen.height - safeArea.yMin - safeArea.height * 0.13f,
            safeArea.width * 0.9f, safeArea.height * 0.085f);
        var style = new GUIStyle(GUI.skin.label)
        {
            alignment = TextAnchor.MiddleCenter,
            wordWrap = true,
            fontSize = fontSize,
            normal = { textColor = Color.white }
        };
        GUI.DrawTexture(bar, Texture2D.blackTexture);
        GUI.Label(bar, prompt, style);
    }

    static Rect CardMenu(Rect safeArea)
    {
        return new Rect(safeArea.x + safeArea.width * 0.05f,
            Screen.height - safeArea.yMax + safeArea.height * 0.025f,
            safeArea.width * 0.9f, safeArea.height * 0.05f);
    }
}
