using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;

public class InertialDyno
{
    private readonly double _totalInertia;
    private readonly double _dampingCoefficient;
    private readonly double _staticFrictionTorque;
    private readonly double _staticFrictionStiffness;
    private readonly double _dt;

    // Buffer to store raw mechanical states
    private readonly List<MechanicState> _rawLog;
    public List<DynoPoint> Results { get; private set; }
    public bool resultCalculated = false;

    public struct MechanicState
    {
        public double PositionRad;          // Crank angle in radians
        public double VelocityRadPerSec;    // omega (rad/s)
        public double AccelerationRadPerSec2; // alpha (rad/s^2)
    }

    public struct DynoPoint
    {
        public double RPM;
        public double TorqueNm;
        public double Horsepower;
    }

    public InertialDyno(
        double inertia,
        double damping,
        double sampleRateHz,
        double staticFrictionTorque = 1.0,
        double staticFrictionStiffness = 30.0)
    {
        _totalInertia = inertia;
        _dampingCoefficient = damping;
        _dt = 1.0 / sampleRateHz;
        _staticFrictionTorque = staticFrictionTorque;
        _staticFrictionStiffness = staticFrictionStiffness;

        _rawLog = new List<MechanicState>();
        Results = new List<DynoPoint>();
    }

    // Accepting SI units directly from the crankshaft model
    public void RecordStep(double posRad, double velRadSec, double accelRadSec2)
    {
        _rawLog.Add(new MechanicState
        {
            PositionRad = posRad,
            VelocityRadPerSec = velRadSec,
            AccelerationRadPerSec2 = accelRadSec2
        });
    }

    public void CalculateDynoCurve()
    {
        if (resultCalculated || _rawLog.Count == 0) return;
        Results.Clear();

        double cycleAccumulatedTorque = 0;
        double cycleAccumulatedRpm = 0;
        int samplesInCycle = 0;

        // Track the starting crank angle of each 4-stroke (720 deg / 4*pi rad) cycle
        double startAngle = _rawLog[0].PositionRad;

        for (int i = 0; i < _rawLog.Count; i++)
        {
            var state = _rawLog[i];

            // Instantaneous indicated torque: T = J*alpha + c*omega + T_static*tanh(k*omega)
            double staticFriction = _staticFrictionTorque * Math.Tanh(_staticFrictionStiffness * state.VelocityRadPerSec);
            double instantTorque = (_totalInertia * state.AccelerationRadPerSec2) + (_dampingCoefficient * state.VelocityRadPerSec) + staticFriction;

            cycleAccumulatedTorque += instantTorque;
            cycleAccumulatedRpm += (state.VelocityRadPerSec * 60.0) / (2.0 * Math.PI);
            samplesInCycle++;

            // Average over one complete 4-stroke cycle (4*pi radians = 720 deg)
            if (Math.Abs(state.PositionRad - startAngle) >= (4.0 * Math.PI))
            {
                double avgTorque = cycleAccumulatedTorque / samplesInCycle;
                double avgRpm = cycleAccumulatedRpm / samplesInCycle;

                if (avgTorque > 0)
                {
                    Results.Add(new DynoPoint
                    {
                        RPM = avgRpm,
                        TorqueNm = avgTorque,
                        Horsepower = (avgTorque * (avgRpm * 2.0 * Math.PI / 60.0)) / 745.7
                    });
                }

                // Reset accumulators for next cycle
                startAngle = state.PositionRad;
                cycleAccumulatedTorque = 0;
                cycleAccumulatedRpm = 0;
                samplesInCycle = 0;
            }
        }

        resultCalculated = true;
        ExportToCSV();
    }

    public void ExportToCSV(string filename = "dyno_results.csv")
    {
        try
        {
            using var writer = new StreamWriter(filename);
            writer.WriteLine("RPM,Torque(Nm),Horsepower");
            foreach (var p in Results)
            {
                writer.WriteLine(string.Format(
                    CultureInfo.InvariantCulture,
                    "{0:F2},{1:F2},{2:F2}",
                    p.RPM, p.TorqueNm, p.Horsepower));
            }
        }
        catch (IOException)
        {
            // Avoid interrupting simulation if file is locked externally
        }
    }
}
