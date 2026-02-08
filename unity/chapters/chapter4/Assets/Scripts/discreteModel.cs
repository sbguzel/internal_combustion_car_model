using System.Threading.Tasks;
using System.Timers;
using UnityEngine;
using UnityEngine.UI;
using TMPro;
using System.Linq;

public class discreteModel : MonoBehaviour
{
    // UI related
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
    
    // Timer related
    private static Timer aTimer;
    static double elapsedTime = 0;
    const double physicsFrequency = 10000; //Hz
    const double sampleTime = 1 / physicsFrequency; //s
    public static int slowMotionValue = 1;
    const double rad2deg = 57.2958;

    // Engine related
    const double Engine_Size = 0.00064842472; //m^3
    const int Number_of_Cylinders = 1;
    const double offset = 0;
    const double internalComponentsInertia = 0.015; //kg.m^2
    const double Crankshaft_Inertia = 0.009594; //kg.m^2
    const double Crankshaft_Viscous_Friction = 0.01; //Nm/(rad/s)
    const double Piston_Diameter = 0.08; //m
    const double Piston_Height = 0.03; //m
    const double Connecting_Rod_Length = 0.125; //m
    const double Flywheel_Radius = 0.075; //m
    const double Flywheel_Thickness = 0.02; //m
    const double Flywheel_Density = 7000; // kg/m^3
    const double Engine_Compression_Ratio = 8;
    const double Camshaft_2_Crankshaft_Ratio = 0.25;
    const double Valve_Diameter = 0.04; //m
    const double Valve_Mass = 0.15; //kg
    const double Valve_Damping = 100; //kg/(m/s)
    const double Valve_SpringCoefficient = 70000; //N/m

    // Objects
    readonly static Block block = new(Engine_Size, Number_of_Cylinders, offset);
    readonly static Crankshaft crankshaft = new(Crankshaft_Inertia, Crankshaft_Viscous_Friction);
    readonly static Piston piston = new(Piston_Diameter, Piston_Height);
    readonly static ConnectingRod connectingRod = new(Connecting_Rod_Length);
    readonly static Camshaft camshaft_properties = new(Camshaft_2_Crankshaft_Ratio);
    readonly static Valve valve_properties = new(Valve_Diameter, Valve_Mass, Valve_Damping, Valve_SpringCoefficient);
    readonly static Flywheel flywheel = new(Flywheel_Radius, Flywheel_Thickness, Flywheel_Density);
    readonly static CylinderHead cylinderHead = new(camshaft_properties, block.numberOfCylinders, valve_properties);
    // Engine instance
    public Engine engine = new(block, crankshaft, piston, connectingRod, cylinderHead, flywheel, Engine_Compression_Ratio, internalComponentsInertia);

    // Algorithm Booleans
    bool startMotion = false;
    bool slowMotion = true;
    bool feed_fuel = false;
    bool starter = false;
    double additionalTorque = 0;

    void Start()
    {
        engine.InitializeParameters(sampleTime);

        aTimer = new(sampleTime * physicsFrequency * 10);
        aTimer.Elapsed += async (sender, e) => await HandleTimer(e);
        aTimer.Start();

        startStopButton.onClick.AddListener(StartStopTask);
        slowMotionButton.onClick.AddListener(SlowMotionTask);
        fuelButton.onClick.AddListener(ToggleFuelTask);
        starterButton.onClick.AddListener(CrankEngineTask);

        InitStates();
    }

    void Update()
    {
        elapsedTimeText.text = "Time : " + elapsedTime.ToString("F3") + " s";

        flywheelGO.transform.SetPositionAndRotation(new Vector3(0, 0, (float)flywheel.thickness * 100 / 2), Quaternion.Euler(new Vector3(0, 0, (float)(crankshaft.theta * rad2deg))));
        flywheelGO.transform.localScale = new Vector3((float)flywheel.radius * 2 * 100, (float)flywheel.radius * 2 * 100, (float)flywheel.thickness * 100 / 2);
        
        crankshaftGO.transform.rotation = Quaternion.Euler(new Vector3(0, 0, (float)(crankshaft.theta * rad2deg)));

        intakeValveGO.transform.position = new Vector3(0, (float)(23.93 - engine.cylinderHead.intakeValves[0].position), (float)(-3));
        intakeCamGO.transform.rotation = Quaternion.Euler(new Vector3(0, 0, (float)(crankshaft.theta / 2 * rad2deg)));

        exhaustValveGO.transform.position = new Vector3(0, (float)(23.93 - engine.cylinderHead.exhaustValves[0].position), (float)(-8));
        exhaustCamGO.transform.rotation = Quaternion.Euler(new Vector3(0, 0, (float)(crankshaft.theta / 2 * rad2deg)));

        pistonGO.transform.position = new Vector3(0, (float)piston.jointPosition*100, (float)(-5.5));
        connectingRodGO.transform.SetPositionAndRotation(pistonGO.transform.position, Quaternion.Euler(new Vector3(0, 0, (float)(-engine.connectingRod.gamma * rad2deg))));

        controlVolumeGO.transform.localScale = new Vector3(1, (float)(engine.pistonAssemblies[0].controlVolume.volume / engine.cylinderHead.combustionChamberVolume), 1);
        controlVolumeMaterial.color = ColorTemperature.TempToColor((float)engine.pistonAssemblies[0].controlVolume.temperature);

        if(engine.crankShaft.theta_dot > 150 && starter) CrankEngineTask();

        if(startMotion)
        {
            if (graphTool_1 != null) graphTool_1.SendValue(slowMotionValue == 1 ? (float)engine.pistonAssemblies[0].controlVolume.temperature : 0.0f);
            if (graphTool_2 != null) graphTool_2.SendValue(slowMotionValue == 1 ? (float)engine.pistonAssemblies[0].torque + (float)additionalTorque : 0.0f);
        }
        
        if(engine.myDyno.resultCalculated)
        {
            dynoGraph.PlotResults(engine.myDyno.Results);

            var results = engine.myDyno.Results;
            // 1. Find the Maximum Horsepower and its corresponding RPM
            var maxPowerEntry = results.OrderByDescending(r => r.Horsepower).First();
            
            // 2. Find the Maximum Torque and its corresponding RPM
            var maxTorqueEntry = results.OrderByDescending(r => r.TorqueNm).First();

            // 3. Format the strings (Standardizing to 0 decimal places for a clean UI)
            powerText.text = string.Format("Max Power : {0} Hp @{1} rpm", 
                maxPowerEntry.Horsepower.ToString("F0"), 
                maxPowerEntry.RPM.ToString("F0"));

            torqueText.text = string.Format("Max Torque : {0} Nm @{1} rpm", 
            maxTorqueEntry.TorqueNm.ToString("F0"), 
            maxTorqueEntry.RPM.ToString("F0"));
        }
    }

    private Task HandleTimer(ElapsedEventArgs ee)
    {
        if(startMotion)
        {
            for (int i = 0; i < slowMotionValue; i++)
            {
                engine.UpdatePhysics(additionalTorque, feed_fuel);
                elapsedTime += sampleTime;
            }
        }

        throw new System.NotImplementedException();
    }

    void InitStates()
    {
        if (startMotion)
        {
            startStopButtonImage.color = Color.green;
        }
        else
        {
            startStopButtonImage.color = Color.red;
        }

        if (slowMotion)
        {
            slowMotionButtonImage.color = Color.green;
        }
        else
        {
            slowMotionButtonImage.color = Color.red;
        }

        if (feed_fuel)
        {
            fuelButtonImage.color = Color.green;
        }
        else
        {
            fuelButtonImage.color = Color.red;
        }

        if (starter)
        {
            starterButtonImage.color = Color.green;
        }
        else
        {
            starterButtonImage.color = Color.red;
        }
    }

    void SlowMotionTask()
    {
        if (!slowMotion)
        {
            slowMotionValue = 1;
            slowMotionButtonImage.color = Color.green;
            slowMotion = true;
        }
        else
        {
            slowMotionValue = (int)(physicsFrequency / 100);
            slowMotionButtonImage.color = Color.red;
            slowMotion = false;
        }
    }

    void ToggleFuelTask()
    {
        feed_fuel = !feed_fuel;

        // Change the color based on the new state
        if (feed_fuel)
        {
            fuelButtonImage.color = Color.green;
        }
        else
        {
            fuelButtonImage.color = Color.red;
        }
    }

    void CrankEngineTask()
    {
        starter = !starter;

        // Change the color based on the new state
        if (starter)
        {
            starterButtonImage.color = Color.green;
            additionalTorque = 30;
        }
        else
        {
            starterButtonImage.color = Color.red;
            additionalTorque = 0;
        }
    }

    void StartStopTask()
    {
        startMotion = !startMotion;

        // Change the color based on the new state
        if (startMotion)
        {
            startStopButtonImage.color = Color.green;
            graphTool_1.startMotion = true;
            graphTool_2.startMotion = true;
        }
        else
        {
            startStopButtonImage.color = Color.red;
            graphTool_1.startMotion = false;
            graphTool_2.startMotion = false;
        }
    }

    private void OnDestroy()
    {
        aTimer.Stop();
    }
    
}