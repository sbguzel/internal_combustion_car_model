using System;

public class ConnectingRod
{
    public double length;
    // State Variables
    public double gamma; // Angle between connecting rod and cylinder axis
    public double beta;  // Angle between connecting rod and crankshaft
    public double tensileForce;

    public ConnectingRod(double length)
    {
        this.length = length;
    }

    public ConnectingRod(ConnectingRod other)
    {
        this.length = other.length;
    }

    public void UpdateKinematics(double crankshaftThrow, double crankshaftAngle, double blockOffset, double pistonJointPosition)
    {
        double sinGamma = (crankshaftThrow * Math.Sin(crankshaftAngle) + blockOffset) / length;
        sinGamma = Math.Max(-1.0, Math.Min(1.0, sinGamma));
        gamma = Math.Asin(sinGamma);
        beta = Math.PI - crankshaftAngle - gamma;
    }
}
