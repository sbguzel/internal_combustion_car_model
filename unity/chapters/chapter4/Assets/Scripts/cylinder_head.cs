using System;

public class CylinderHead{
    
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
        combustionChamberVolume = pistonVolume / (compressionRatio - 1);
    }
    
    public void UpdateValveDynamics()
    {
        for (int i = 0; i < intakeValves.Length; i++)
        {
            double intakeLobePosition = camshaft.GetLobePosition(camshaft.angle + i * (2 * Math.PI / intakeValves.Length));
            intakeValves[i].Dynamics(intakeLobePosition);

            double exhaustLobePosition = camshaft.GetLobePosition(camshaft.angle + Math.PI / 2 + i * (2 * Math.PI / exhaustValves.Length));
            exhaustValves[i].Dynamics(exhaustLobePosition);
        }
    }
}