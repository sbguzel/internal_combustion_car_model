using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Threading.Tasks;

public class InertialDyno
{
    private readonly double _totalInertia; 
    private readonly double _dampingCoefficient;
    private readonly double _dt;

    // Buffer to store raw mechanical states
    private List<MechanicState> _rawLog; 
    public List<DynoPoint> Results { get; private set; }
    public bool resultCalculated = false;

    public struct MechanicState
    {
        public double PositionRad; // Crank angle in Radians
        public double VelocityRadPerSec; // omega
        public double AccelerationRadPerSec2; // alpha
    }

    public struct DynoPoint
    {
        public double RPM;
        public double TorqueNm;
        public double Horsepower;
    }

    public InertialDyno(double inertia, double damping, double sampleRateHz)
    {
        _totalInertia = inertia;
        _dampingCoefficient = damping;
        _dt = 1.0 / sampleRateHz;
        
        _rawLog = new List<MechanicState>();
        Results = new List<DynoPoint>();
    }

    // Now accepting SI units directly from your crankshaft model
    public void RecordStep(double posRad, double velRadSec, double accelRadSec2)
    {
        _rawLog.Add(new MechanicState { 
            PositionRad = posRad, 
            VelocityRadPerSec = velRadSec, 
            AccelerationRadPerSec2 = accelRadSec2 
        });
    }

    public void CalculateDynoCurve()
    {
        if(resultCalculated || _rawLog.Count == 0) return;
        Results.Clear();

        double cycleAccumulatedTorque = 0;
        double cycleAccumulatedRpm = 0;
        int samplesInCycle = 0;
        
        // We track the starting position of the cycle
        double startAngle = _rawLog[0].PositionRad;

        for (int i = 0; i < _rawLog.Count; i++)
        {
            var state = _rawLog[i];

            // 1. Calculate Instantaneous Brake Torque: T = J*alpha + B*omega + 1 Nm constant friction
            double instantTorque = (_totalInertia * state.AccelerationRadPerSec2) + (_dampingCoefficient * state.VelocityRadPerSec) + 1.0;
            
            cycleAccumulatedTorque += instantTorque;
            cycleAccumulatedRpm += (state.VelocityRadPerSec * 60.0) / (2.0 * Math.PI);
            samplesInCycle++;

            // 2. Check if we have completed a full 4-stroke cycle (720 degrees / 4*Pi radians)
            // We use the position change to trigger the average
            if (Math.Abs(state.PositionRad - startAngle) >= (2.0 * Math.PI * 2.0))
            {
                double avgTorque = cycleAccumulatedTorque / samplesInCycle;
                double avgRpm = cycleAccumulatedRpm / samplesInCycle;

                Results.Add(new DynoPoint
                {
                    RPM = avgRpm,
                    TorqueNm = avgTorque,
                    Horsepower = (avgTorque * (avgRpm * 2 * Math.PI / 60.0)) / 745.7
                });

                // Reset for next cycle
                startAngle = state.PositionRad;
                cycleAccumulatedTorque = 0;
                cycleAccumulatedRpm = 0;
                samplesInCycle = 0;
            }
        }

        resultCalculated = true;
        ExportToCSV().Wait();
    }

    public async Task ExportToCSV()
    {
        string filename = "dyno_results.csv";
        using var writer = new StreamWriter(filename);
        await writer.WriteLineAsync("RPM,Torque(Nm),Horsepower");
        foreach (var p in Results)
        {
            // Filter out any negative "compression" noise that survived averaging
            if (p.TorqueNm > 0)
                await writer.WriteLineAsync($"{p.RPM:F2},{p.TorqueNm:F2},{p.Horsepower:F2}");
        }
    }
}