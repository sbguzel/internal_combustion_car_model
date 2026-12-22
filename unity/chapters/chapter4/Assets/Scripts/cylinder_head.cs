using System;

public class CylinderHead
{
    public Camshaft camshaft;
    public double combustionChamberVolume;
    public Valve[] intakeValves;
    public Valve[] exhaustValves;

    public CylinderHead(Camshaft camshaft_properties, int numberOfValves, Valve valve_properties)
    {
        camshaft = new Camshaft(camshaft_properties);

        intakeValves = new Valve[numberOfValves];
        exhaustValves = new Valve[numberOfValves];

        for (int i = 0; i < numberOfValves; i++)
        {
            intakeValves[i] = new Valve(valve_properties);
            exhaustValves[i] = new Valve(valve_properties);
        }
    }

    public void SetCombustionChamberVolume(double pistonVolume, double compressionRatio)
    {
        combustionChamberVolume = pistonVolume / (compressionRatio - 1.0);
    }

    public void UpdateValveDynamics()
    {
        int cylinderCount = intakeValves.Length;
        for (int i = 0; i < cylinderCount; i++)
        {
            // Phase offset for cylinder i on the camshaft (2*pi/N corresponds to 4*pi/N on the crankshaft)
            double cylinderCamOffset = i * (2.0 * Math.PI / cylinderCount);

            double intakeLobePosition = camshaft.GetLobePosition(cylinderCamOffset);
            intakeValves[i].Dynamics(intakeLobePosition);

            double exhaustLobePosition = camshaft.GetLobePosition(Math.PI / 2.0 + cylinderCamOffset);
            exhaustValves[i].Dynamics(exhaustLobePosition);
        }
    }
}
