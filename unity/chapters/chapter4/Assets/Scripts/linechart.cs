using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using TMPro;
using UnityEngine.UI;

public class linechart : MonoBehaviour
{
    public Transform canvasParent;
    // Graph overall size
    public float borderWidth;
    public float borderLength;
    // Graph bottom left is origin, ui center is zero
    public float posX;
    public float posY;
    public float posZ;
    // Customization
    public float x_min;
    public float x_max;
    public float x_interval;
    public float y_min;
    public float y_max;
    public float y_interval;
    public float axisThickness;
    public float lineThickness;
    public float borderThickness;
    public float intervalThickness;
    public Color lineColor;
    public Color axisColor;
    public Color borderColor;
    public Color intervalColor;

    // Private Variables
    private GameObject frameGO;
    private LineRenderer x_axis;
    private LineRenderer y_axis;
    private List<float> buffer;
    private LineRenderer line;
    private float elapsedTime = 0;
    static readonly double physicsFrequency = 50.0f; // Hz
    private float newValue = 0;
    public bool startMotion = false;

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
        GameObject bordersParent = new("Frame");
        bordersParent.transform.SetParent(parent);
        bordersParent.transform.SetLocalPositionAndRotation(position, Quaternion.Euler(new Vector3(0, 0, 0)));
        bordersParent.transform.localScale = new Vector3(1.0f, 1.0f, 1.0f);

        SetupOneLine("border_0", bordersParent.transform, new Vector3(0, 0, 1), borderWidth, false, borderColor, borderThickness);
        SetupOneLine("border_1", bordersParent.transform, new Vector3(0, 0, 1), borderLength, true, borderColor, borderThickness);
        SetupOneLine("border_2", bordersParent.transform, new Vector3(0, borderLength, 1), borderWidth, false, borderColor, borderThickness);
        SetupOneLine("border_3", bordersParent.transform, new Vector3(borderWidth, 0, 1), borderLength, true, borderColor, borderThickness);

        return bordersParent;
    }

    void PlaceAxis(Transform parent)
    {
        float x_axis_pos = y_min <= 0 ? borderLength * Math.Abs(y_min) / (y_max - y_min) : 0;
        x_axis = SetupOneLine("x_axis", parent, new Vector3(0, x_axis_pos, 0), borderWidth, false, axisColor, axisThickness);

        float y_axis_pos = x_min <= 0 ? borderWidth * Math.Abs(x_min) / (x_max - x_min) : 0;
        y_axis = SetupOneLine("y_axis", parent, new Vector3(y_axis_pos, 0, 0), borderLength, true, axisColor, axisThickness);
    }

    LineRenderer InitializeLine(Transform parent, List<float> buffer)
    {
        int elementNumber = buffer.Count;

        // 1. Create a child GameObject for the line
        GameObject lineGO = new("line");
        lineGO.transform.SetParent(parent);

        // 2. Add or get the LineRenderer component
        if (!lineGO.TryGetComponent<LineRenderer>(out var dataline))
        {
            dataline = lineGO.AddComponent<LineRenderer>();
        }

        dataline.useWorldSpace = false;
        dataline.transform.SetLocalPositionAndRotation(new Vector3(0, 0, -2), Quaternion.Euler(new Vector3(0, 0, 0)));
        dataline.transform.localScale = new Vector3(1.0f, 1.0f, 1.0f);

        // 3. Set properties
        dataline.material = new Material(Shader.Find("Sprites/Default")); // Basic white material
        dataline.startColor = lineColor;
        dataline.endColor = lineColor;
        dataline.startWidth = lineThickness;
        dataline.endWidth = lineThickness;

        dataline.positionCount = elementNumber;

        float stepSize = borderWidth / (elementNumber - 1);

        for (int i = 0; i < elementNumber; i++)
        {
            dataline.SetPosition(i, new Vector3(i * stepSize, x_axis.transform.localPosition.y, 0));
        }

        return dataline;
    }

    void InitializeIntervals(Transform parent)
    {
        int numberOfLines = (int)Math.Round((y_max - y_min) / y_interval);
        for (int i = 0; i <= numberOfLines; i++)
        {
            float pos = borderLength * ((y_min + y_interval * i) / (y_max - y_min));
            SetupOneLine("interval", parent, new Vector3(0, x_axis.transform.localPosition.y + pos, 0), borderWidth, false, intervalColor, intervalThickness);
            CreateUIText(parent, (y_min + y_interval * i).ToString("F1"), new Vector3(-25, x_axis.transform.localPosition.y + pos, 0), 10f, Color.white);
        }
    }

    public void SendValue(float newValue)
    {
        this.newValue = newValue;
    }

    void UpdateGraph()
    {
        buffer.Add(newValue);
        buffer.RemoveAt(0);

        int elementNumber = buffer.Count;
        float stepSize = borderWidth / (elementNumber - 1);

        for (int i = 0; i < elementNumber; i++)
        {
            float mappedData = (buffer[i] / (y_max - y_min)) * borderLength;
            line.SetPosition(i, new Vector3(i * stepSize, x_axis.transform.localPosition.y + mappedData, 0));
        }
    }
    
    private TextMeshProUGUI CreateUIText(Transform parent, string text, Vector3 anchoredPosition, float fontSize, Color color)
    {
        // 1. Create a new GameObject with the TextMeshProUGUI component
        GameObject textObject = new GameObject(text, typeof(TextMeshProUGUI));
        
        // 2. Parent the new object to the Canvas
        textObject.transform.SetParent(parent, false); 
        
        // 3. Get the RectTransform and TMP component
        RectTransform rectTransform = textObject.GetComponent<RectTransform>();
        TextMeshProUGUI tmp = textObject.GetComponent<TextMeshProUGUI>();

        // 4. Set positioning relative to the canvas
        rectTransform.SetLocalPositionAndRotation(anchoredPosition, Quaternion.Euler(new Vector3(0, 0, 0)));
        rectTransform.sizeDelta = new Vector2(60, 20); // Set size for the text box

        // 5. Configure text properties
        tmp.text = text;
        tmp.fontSize = fontSize;
        tmp.color = color;
        tmp.alignment = TextAlignmentOptions.Midline; // UI text typically uses Midline alignment

        return tmp;
    }

    // Start is called once before the first execution of Update after the MonoBehaviour is created
    void Start()
    {
        frameGO = CreateFrame(canvasParent, new Vector3(posX, posY, posZ));
        PlaceAxis(frameGO.transform);
        InitializeIntervals(frameGO.transform);
        buffer = new List<float>((int)((x_max - x_min) * physicsFrequency) + 1);
        buffer = Enumerable.Repeat(0.0f, (int)((x_max - x_min) * physicsFrequency) + 1).ToList();
        line = InitializeLine(frameGO.transform, buffer);
    }
    
    void FixedUpdate()
    {
        if(startMotion)
        {
            // Use Time.fixedDeltaTime, which is Unity's built-in value for the fixed step
            elapsedTime += Time.fixedDeltaTime; 
            
            // Now this function is called on the main thread and will work
            UpdateGraph();
        }
    }

    // Update is called once per frame
    void Update()
    {
        
    }
}
