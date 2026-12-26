using UnityEngine;
using Unity.Robotics.ROSTCPConnector;
using Unity.Robotics.ROSTCPConnector.ROSGeometry;
using RosMessageTypes.Geometry;

/// <summary>
/// Draws the same bin-path picture as RViz: red = obstacle-blind path, green = executed path,
/// dots = where the red path would hit. Creates itself on Play, no scene edit needed.
/// </summary>
public class PathLineVisualizer : MonoBehaviour
{
    private LineRenderer direct, planned;
    private GameObject[] dots = new GameObject[0];
    private Material red, green;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    private static void Create()
    {
        new GameObject("PathLines").AddComponent<PathLineVisualizer>();
    }

    private void Start()
    {
        red = new Material(Shader.Find("Sprites/Default")) { color = new Color(1f, 0.1f, 0.1f) };
        green = new Material(Shader.Find("Sprites/Default")) { color = new Color(0.1f, 0.9f, 0.2f) };
        direct = NewLine("direct", red);
        planned = NewLine("planned", green);

        ROSConnection ros = ROSConnection.GetOrCreateInstance();
        ros.Subscribe<PoseArrayMsg>("/uc8/path/direct", m => Show(direct, m));
        ros.Subscribe<PoseArrayMsg>("/uc8/path/planned", m => Show(planned, m));
        ros.Subscribe<PoseArrayMsg>("/uc8/path/hits", ShowHits);
    }

    private LineRenderer NewLine(string lineName, Material material)
    {
        GameObject child = new GameObject(lineName);
        child.transform.SetParent(transform, false);
        LineRenderer line = child.AddComponent<LineRenderer>();
        line.material = material;
        line.widthMultiplier = 0.012f;
        line.positionCount = 0;
        return line;
    }

    // ROS world = base_link = Unity world origin in this workcell
    private static Vector3 ToUnity(PoseMsg pose)
    {
        return pose.position.From<FLU>();
    }

    private static void Show(LineRenderer line, PoseArrayMsg msg)
    {
        line.positionCount = msg.poses.Length;
        for (int i = 0; i < msg.poses.Length; i++) line.SetPosition(i, ToUnity(msg.poses[i]));
    }

    private void ShowHits(PoseArrayMsg msg)
    {
        foreach (GameObject dot in dots) Destroy(dot);
        dots = new GameObject[msg.poses.Length];
        for (int i = 0; i < dots.Length; i++)
        {
            dots[i] = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            Destroy(dots[i].GetComponent<Collider>()); // picture only, must not touch the physics
            dots[i].transform.SetParent(transform, false);
            dots[i].transform.position = ToUnity(msg.poses[i]);
            dots[i].transform.localScale = Vector3.one * 0.06f;
            dots[i].GetComponent<Renderer>().material = red;
        }
    }
}
