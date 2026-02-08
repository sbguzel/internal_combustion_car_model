using System;
using System.Collections.Generic;
using UnityEngine;
using TMPro;

public class UnityDynoPlotter : MonoBehaviour
{
    [Header("Hierarchy")]
    public Transform canvasParent;
    
    [Header("Graph Dimensions")]
    public float borderWidth;
    public float borderLength;
    public float posX;
    public float posY;
    public float posZ;

    [Header("Visuals")]
    // Customization
    public float rpmMin;
    public float rpmMax;
    public float y_max;
    public float y_interval;
    public float x_interval;
    public float axisThickness;
    public float lineThickness;
    public float borderThickness;
    public float intervalThickness;
    public Color axisColor;
    public Color borderColor;
    public Color intervalColor;
    public Color torqueColor = Color.blue;
    public Color hpColor = Color.red;

    private GameObject frameGO;
    private LineRenderer x_axis;
    private LineRenderer torqueLine;
    private LineRenderer hpLine;
    bool plotReady = false;

    void Start()
    {
        InitializeGraph();
    }

    /// <summary>
    /// Programmatically creates the graph frame and axis based on your UI style.
    /// </summary>
    public void InitializeGraph()
    {
        frameGO = CreateFrame(canvasParent, new Vector3(posX, posY, posZ));
        PlaceAxis(frameGO.transform);
        InitializeIntervals(frameGO.transform);

        torqueLine = CreateDataLine("Torque_Line", torqueColor);
        hpLine = CreateDataLine("HP_Line", hpColor);
    }

    void InitializeIntervals(Transform parent)
    {
        int numberOfLines = (int)Math.Round((y_max - 0) / y_interval);
        for (int i = 0; i <= numberOfLines; i++)
        {
            float pos = borderLength * ((0 + y_interval * i) / (y_max - 0));
            SetupOneLine("interval", parent, new Vector3(0, x_axis.transform.localPosition.y + pos, 0), borderWidth, false, intervalColor, intervalThickness);
            CreateUIText(parent, (0 + y_interval * i).ToString("F1"), new Vector3(-25, x_axis.transform.localPosition.y + pos, 0), 10f, Color.white);
        }

        numberOfLines = (int)Math.Round((rpmMax - 0) / x_interval);
        for (int i = 0; i <= numberOfLines; i++)
        {
            float pos = borderWidth * ((0 + x_interval * i) / (rpmMax - 0));
            SetupOneLine("interval", parent, new Vector3(x_axis.transform.localPosition.x + pos, 0, 0), borderLength, true, intervalColor, intervalThickness);
            CreateUIText(parent, (0 + x_interval * i).ToString("F1"), new Vector3(x_axis.transform.localPosition.x + pos, -25, 0), 10f, Color.white);
        }
    }

    void PlaceAxis(Transform parent)
    {
        x_axis = SetupOneLine("RPM_Axis", parent, new Vector3(0, 0, 0), borderWidth, false, axisColor, axisThickness);
        SetupOneLine("Torque_Power_Axis", parent, new Vector3(0, 0, 0), borderLength, true, axisColor, axisThickness);
    }

    private LineRenderer CreateDataLine(string name, Color color)
    {
        GameObject go = new GameObject(name);
        go.transform.SetParent(frameGO.transform);
        go.transform.localPosition = new Vector3(0, 0, -1); // Keep in front of frame
        
        LineRenderer lr = go.AddComponent<LineRenderer>();
        lr.useWorldSpace = false;
        lr.material = new Material(Shader.Find("Sprites/Default"));
        lr.startColor = color;
        lr.endColor = color;
        lr.startWidth = lineThickness;
        lr.endWidth = lineThickness;
        lr.positionCount = 0;
        return lr;
    }

    /// <summary>
    /// Maps the InertialDyno results to the UI graph space.
    /// </summary>
    public void PlotResults(List<InertialDyno.DynoPoint> results)
    {
        if (results == null || results.Count == 0 || plotReady) return;

        InitializeLine(torqueLine, results.Count, torqueColor);
        InitializeLine(hpLine, results.Count, hpColor);

        for (int i = 0; i < results.Count; i++)
        {
            var p = results[i];
            // Normalize Torque and HP to Y position
            float yTorqueNorm = (float)p.TorqueNm / y_max;
            float yHpNorm = (float)p.Horsepower / y_max;

            float yTorquePos = yTorqueNorm * borderLength;
            float yHpPos = yHpNorm * borderLength;

            torqueLine.SetPosition(i, new Vector3((float)p.RPM / rpmMax * borderWidth, x_axis.transform.localPosition.y + yTorquePos, 0));
            hpLine.SetPosition(i, new Vector3((float)p.RPM / rpmMax * borderWidth, x_axis.transform.localPosition.y + yHpPos, 0));
        }

        plotReady = true;
    }

    void InitializeLine(LineRenderer lineGO, int elementNumber, Color lineColor)
    {
        lineGO.useWorldSpace = false;
        lineGO.transform.SetLocalPositionAndRotation(new Vector3(0, 0, -2), Quaternion.Euler(new Vector3(0, 0, 0)));
        lineGO.transform.localScale = new Vector3(1.0f, 1.0f, 1.0f);

        // 3. Set properties
        lineGO.material = new Material(Shader.Find("Sprites/Default")); // Basic white material
        lineGO.startColor = lineColor;
        lineGO.endColor = lineColor;
        lineGO.startWidth = lineThickness;
        lineGO.endWidth = lineThickness;

        lineGO.positionCount = elementNumber;

        float stepSize = borderWidth / (elementNumber - 1);

        for (int i = 0; i < elementNumber; i++)
        {
            lineGO.SetPosition(i, new Vector3(i * stepSize, x_axis.transform.localPosition.y, 0));
        }

    }

    private LineRenderer SetupOneLine(string name, Transform parent, Vector3 startPosition, float length, bool vertical, Color color, float width)
    {
        // 1. Create a child GameObject for the line
        GameObject lineGO = new(name);
        lineGO.transform.SetParent(parent);

        // 2. Add or get the LineRenderer component
        if (!lineGO.TryGetComponent<LineRenderer>(out var lr))
        {
            lr = lineGO.AddComponent<LineRenderer>();
        }

        lr.useWorldSpace = false;
        lr.transform.SetLocalPositionAndRotation(startPosition, Quaternion.Euler(new Vector3(0, 0, 0)));
        lr.transform.localScale = new Vector3(1.0f, 1.0f, 1.0f);

        // 3. Set properties
        lr.material = new Material(Shader.Find("Sprites/Default")); // Basic white material
        lr.startColor = color;
        lr.endColor = color;
        lr.startWidth = width;
        lr.endWidth = width;

        lr.positionCount = 2;
        lr.SetPosition(0, new Vector3(0,0,0));
        if (vertical) lr.SetPosition(1, new Vector3(0, length, 0));
        else lr.SetPosition(1, new Vector3(length, 0, 0));

        return lr;
    }

    private GameObject CreateFrame(Transform parent, Vector3 position)
    {
        GameObject bordersParent = new("Dyno_Frame");
        bordersParent.transform.SetParent(parent);
        bordersParent.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(new Vector3(0, 0, 0)));
        bordersParent.transform.localScale = new Vector3(1.0f, 1.0f, 1.0f);

        SetupOneLine("border_0", bordersParent.transform, new Vector3(0, 0, 1), borderWidth, false, borderColor, borderThickness);
        SetupOneLine("border_1", bordersParent.transform, new Vector3(0, 0, 1), borderLength, true, borderColor, borderThickness);
        SetupOneLine("border_2", bordersParent.transform, new Vector3(0, borderLength, 1), borderWidth, false, borderColor, borderThickness);
        SetupOneLine("border_3", bordersParent.transform, new Vector3(borderWidth, 0, 1), borderLength, true, borderColor, borderThickness);

        return bordersParent;
    }

    private void CreateUIText(Transform parent, string text, Vector3 pos, float size, Color col)
    {
        GameObject go = new GameObject("Label_" + text, typeof(TextMeshProUGUI));
        go.transform.SetParent(parent, false);
        RectTransform rt = go.GetComponent<RectTransform>();
        rt.localPosition = pos;
        rt.sizeDelta = new Vector2(100, 50);
        TextMeshProUGUI tmp = go.GetComponent<TextMeshProUGUI>();
        tmp.text = text; tmp.fontSize = size; tmp.color = col;
        tmp.alignment = TextAlignmentOptions.Center;
    }
}