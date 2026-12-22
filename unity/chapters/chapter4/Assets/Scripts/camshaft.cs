using System;

public class Camshaft
{
    // Constant Parameter
    public double gearRatio; // Camshaft to crankshaft gear ratio (0.5 for 4-stroke)
    // State variable
    public double angle;

    public Camshaft(double gearRatio)
    {
        this.gearRatio = gearRatio;
    }

    public Camshaft(Camshaft other)
    {
        this.gearRatio = other.gearRatio;
    }

    public void SetAngle(double crankshaftAngle)
    {
        angle = crankshaftAngle * gearRatio;
    }

    public double GetLobePosition(double phaseAngle)
    {
        double camPhase = (angle + phaseAngle) % (2.0 * Math.PI);
        if (camPhase < 0) camPhase += 2.0 * Math.PI;
        return Math.Pow(Math.E, -Math.Pow(2.0 * camPhase - Math.PI / 2.0, 4));
    }
}
