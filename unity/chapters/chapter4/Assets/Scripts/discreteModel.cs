using System;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;
using TMPro;

public class discreteModel : MonoBehaviour
{
    // UI related (preserve exact field names for SampleScene.unity Inspector bindings)
    public GameObject crankshaftGO;
    public GameObject pistonGO;
    public GameObject connectingRodGO;
    public GameObject exhaustCamGO;
    public GameObject exhaustValveGO;
    public GameObject intakeCamGO;
    public GameObject intakeValveGO;
    public GameObject controlVolumeGO;
    public GameObject flywheelGO;
    public Material controlVolumeMaterial;
    public linechart graphTool_1;
    public linechart graphTool_2;
    public UnityDynoPlotter dynoGraph;
    public Button startStopButton;
    public Image startStopButtonImage;
    public Button slowMotionButton;
    public Image slowMotionButtonImage;
    public Button fuelButton;
    public Image fuelButtonImage;
    public Button starterButton;
    public Image starterButtonImage;
    public TMP_Text elapsedTimeText;
    public TMP_Text powerText;
    public TMP_Text torqueText;

    // Simulation timing (deterministic FixedUpdate sub-stepping, thread-safe)
    private double elapsedTime = 0;
    private const double physicsFrequency = 10000.0; // Hz
    private const double sampleTime = 1.0 / physicsFrequency; // 0.0001 s
    public static int slowMotionValue = 1;
    private const double rad2deg = 180.0 / Math.PI;
    private const int slowMotionDivisor = 100;

    // Engine parameters (SI units)
    private const double Engine_Size = 0.00064842472; // m^3
    private const int Number_of_Cylinders = 1;
    private const double offset = 0;
    private const double internalComponentsInertia = 0.015; // kg*m^2
    private const double Crankshaft_Inertia = 0.009594; // kg*m^2
    private const double Crankshaft_Viscous_Friction = 0.01; // Nm/(rad/s)
    private const double Piston_Diameter = 0.08; // m
    private const double Piston_Height = 0.03; // m
    private const double Connecting_Rod_Length = 0.125; // m
    private const double Flywheel_Radius = 0.075; // m
    private const double Flywheel_Thickness = 0.02; // m
    private const double Flywheel_Density = 7000; // kg/m^3
    private const double Engine_Compression_Ratio = 8;
    private const double Camshaft_2_Crankshaft_Ratio = 0.5; // True 4-stroke 2:1 crank-to-cam ratio
    private const double Valve_Diameter = 0.04; // m
    private const double Valve_Mass = 0.15; // kg
    private const double Valve_Damping = 100; // N*s/m
    private const double Valve_SpringCoefficient = 70000; // N/m

    // Engine component instances (per-session instance fields so Play Mode restarts cleanly)
    private Block block;
    private Crankshaft crankshaft;
    private Piston piston;
    private ConnectingRod connectingRod;
    private Camshaft camshaft_properties;
    private Valve valve_properties;
    private Flywheel flywheel;
    private CylinderHead cylinderHead;
    public Engine engine;

    // Control flags
    private bool startMotion = false;
    private bool slowMotion = true;
    private bool feed_fuel = false;
    private bool starter = false;
    private double additionalTorque = 0;
    private bool dynoUiUpdated = false;

    void Awake()
    {
        block = new Block(Engine_Size, Number_of_Cylinders, offset);
        crankshaft = new Crankshaft(Crankshaft_Inertia, Crankshaft_Viscous_Friction);
        piston = new Piston(Piston_Diameter, Piston_Height);
        connectingRod = new ConnectingRod(Connecting_Rod_Length);
        camshaft_properties = new Camshaft(Camshaft_2_Crankshaft_Ratio);
        valve_properties = new Valve(Valve_Diameter, Valve_Mass, Valve_Damping, Valve_SpringCoefficient);
        flywheel = new Flywheel(Flywheel_Radius, Flywheel_Thickness, Flywheel_Density);
        cylinderHead = new CylinderHead(camshaft_properties, block.numberOfCylinders, valve_properties);
        engine = new Engine(block, crankshaft, piston, connectingRod, cylinderHead, flywheel, Engine_Compression_Ratio, internalComponentsInertia);
        engine.InitializeParameters(sampleTime);
        slowMotionValue = 1;
    }

    void Start()
    {
        startStopButton.onClick.AddListener(StartStopTask);
        slowMotionButton.onClick.AddListener(SlowMotionTask);
        fuelButton.onClick.AddListener(ToggleFuelTask);
        starterButton.onClick.AddListener(CrankEngineTask);

        InitStates();
    }

    void FixedUpdate()
    {
        if (!startMotion) return;

        // Real-time: Time.fixedDeltaTime / sampleTime (e.g., 0.02 / 0.0001 = 200 substeps @ 50 Hz = 10 kHz)
        // Slow-motion: 1/100x real-time speed (e.g., 2 substeps per FixedUpdate)
        int realtimeSteps = Math.Max(1, (int)Math.Round(Time.fixedDeltaTime / sampleTime));
        int subSteps = slowMotion ? Math.Max(1, realtimeSteps / slowMotionDivisor) : realtimeSteps;

        for (int i = 0; i < subSteps; i++)
        {
            if (engine.crankShaft.theta_dot > 150.0 && starter)
            {
                CrankEngineTask();
            }

            engine.UpdatePhysics(additionalTorque, feed_fuel);
            elapsedTime += sampleTime;
        }

        var primaryCylinder = engine.pistonAssemblies[0];
        if (graphTool_1 != null)
        {
            graphTool_1.SendValue(slowMotion ? (float)primaryCylinder.controlVolume.temperature : 0.0f);
        }
        if (graphTool_2 != null)
        {
            graphTool_2.SendValue(slowMotion ? (float)(primaryCylinder.torque + additionalTorque) : 0.0f);
        }
    }

    void Update()
    {
        elapsedTimeText.text = "Time : " + elapsedTime.ToString("F3") + " s";

        var primaryCylinder = engine.pistonAssemblies[0];

        flywheelGO.transform.SetPositionAndRotation(
            new Vector3(0, 0, (float)flywheel.thickness * 100f / 2f),
            Quaternion.Euler(new Vector3(0, 0, (float)(crankshaft.theta * rad2deg))));
        flywheelGO.transform.localScale = new Vector3(
            (float)flywheel.radius * 2f * 100f,
            (float)flywheel.radius * 2f * 100f,
            (float)flywheel.thickness * 100f / 2f);

        crankshaftGO.transform.rotation = Quaternion.Euler(new Vector3(0, 0, (float)(crankshaft.theta * rad2deg)));

        float camAngleDeg = (float)(engine.cylinderHead.camshaft.angle * rad2deg);
        intakeValveGO.transform.position = new Vector3(0, (float)(23.92 - engine.cylinderHead.intakeValves[0].lift * 100.0), -3f);
        intakeCamGO.transform.rotation = Quaternion.Euler(new Vector3(0, 0, camAngleDeg));

        exhaustValveGO.transform.position = new Vector3(0, (float)(23.92 - engine.cylinderHead.exhaustValves[0].lift * 100.0), -8f);
        exhaustCamGO.transform.rotation = Quaternion.Euler(new Vector3(0, 0, camAngleDeg));

        pistonGO.transform.position = new Vector3(0, (float)(primaryCylinder.piston.jointPosition * 100.0), -5.5f);
        connectingRodGO.transform.SetPositionAndRotation(
            pistonGO.transform.position,
            Quaternion.Euler(new Vector3(0, 0, (float)(-primaryCylinder.connectingRod.gamma * rad2deg))));

        controlVolumeGO.transform.localScale = new Vector3(
            1f,
            (float)(primaryCylinder.controlVolume.volume / engine.cylinderHead.combustionChamberVolume),
            1f);
        controlVolumeMaterial.color = ColorTemperature.TempToColor((float)primaryCylinder.controlVolume.temperature);

        if (engine.myDyno.resultCalculated && !dynoUiUpdated)
        {
            var results = engine.myDyno.Results;
            if (results != null && results.Count > 0)
            {
                dynoGraph.PlotResults(results);

                var maxPowerEntry = results.OrderByDescending(r => r.Horsepower).First();
                var maxTorqueEntry = results.OrderByDescending(r => r.TorqueNm).First();

                powerText.text = string.Format("Max Power : {0} Hp @{1} rpm",
                    maxPowerEntry.Horsepower.ToString("F0"),
                    maxPowerEntry.RPM.ToString("F0"));

                torqueText.text = string.Format("Max Torque : {0} Nm @{1} rpm",
                    maxTorqueEntry.TorqueNm.ToString("F0"),
                    maxTorqueEntry.RPM.ToString("F0"));
            }
            dynoUiUpdated = true;
        }
    }

    private void InitStates()
    {
        startStopButtonImage.color = startMotion ? Color.green : Color.red;
        slowMotionButtonImage.color = slowMotion ? Color.green : Color.red;
        fuelButtonImage.color = feed_fuel ? Color.green : Color.red;
        starterButtonImage.color = starter ? Color.green : Color.red;
    }

    private void SlowMotionTask()
    {
        slowMotion = !slowMotion;
        slowMotionValue = slowMotion ? 1 : slowMotionDivisor;
        slowMotionButtonImage.color = slowMotion ? Color.green : Color.red;
    }

    private void ToggleFuelTask()
    {
        feed_fuel = !feed_fuel;
        fuelButtonImage.color = feed_fuel ? Color.green : Color.red;
    }

    private void CrankEngineTask()
    {
        starter = !starter;
        starterButtonImage.color = starter ? Color.green : Color.red;
        additionalTorque = starter ? 30.0 * Number_of_Cylinders : 0.0;
    }

    private void StartStopTask()
    {
        startMotion = !startMotion;
        startStopButtonImage.color = startMotion ? Color.green : Color.red;
        if (graphTool_1 != null) graphTool_1.startMotion = startMotion;
        if (graphTool_2 != null) graphTool_2.startMotion = startMotion;
    }
}
