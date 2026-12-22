using System;

public class PistonAssembly
{
    public Piston piston;
    public ControlVolume controlVolume = new();
    public ConnectingRod connectingRod;
    // Cylinder phase & ignition state
    public double phaseOffset;
    public double timingOfIgnition;
    public bool sparkOccurred;
    // Output state
    public double torque;

    public PistonAssembly(
        Piston pistonTemplate,
        ConnectingRod connectingRodTemplate,
        double crankShaftThrow,
        double blockOffset,
        double phaseOffset,
        double timingOfIgnition = 2.0 * Math.PI)
    {
        // Clone per-cylinder mechanical instances so multi-cylinder engines never share mutable state
        this.piston = new Piston(pistonTemplate);
        this.connectingRod = new ConnectingRod(connectingRodTemplate);
        this.phaseOffset = phaseOffset;
        this.timingOfIgnition = timingOfIgnition;
        this.sparkOccurred = false;
        this.piston.CalculateDeadCenterPositions(crankShaftThrow, this.connectingRod.length, blockOffset);
    }

    public void InitializeStates(double combustionChamberVolume)
    {
        controlVolume.InitializeVolume(piston.area * (piston.TDC - piston.topPosition) + combustionChamberVolume);
    }

    public double GetLocalCycleAngle(double crankshaftAngle)
    {
        double localAngle = (crankshaftAngle + phaseOffset) % (4.0 * Math.PI);
        if (localAngle < 0) localAngle += 4.0 * Math.PI;
        return localAngle;
    }

    public void UpdateKinematics(double crankshaftAngle, double crankShaftThrow, double blockOffset)
    {
        double localAngle = crankshaftAngle + phaseOffset;
        // Update piston position based on this cylinder's crank angle
        piston.UpdatePosition(localAngle, crankShaftThrow, connectingRod.length, blockOffset);
        // Update connecting rod kinematics based on piston position
        connectingRod.UpdateKinematics(crankShaftThrow, localAngle, blockOffset, piston.jointPosition);
    }

    public void UpdateThermodynamics(CylinderHead cylinderHead, int index, bool spark, bool fuel)
    {
        // Update control volume state based on piston position
        double newVolume = piston.area * (piston.TDC - piston.topPosition) + cylinderHead.combustionChamberVolume;

        if (spark && !sparkOccurred)
        {
            controlVolume.IgniteFuelAirMixture(fuel);
            sparkOccurred = true;
        }

        bool intakeOpen = cylinderHead.intakeValves[index].isOpen;
        bool exhaustOpen = cylinderHead.exhaustValves[index].isOpen;

        if (intakeOpen && !exhaustOpen)
        {
            // Intake stroke (open isobaric mixing)
            controlVolume.AddVolumeIsobaric(newVolume);
        }
        else if (!intakeOpen && !exhaustOpen)
        {
            // Compression or Power (Expansion) stroke (closed isentropic)
            controlVolume.ChangeVolumeIsentropic(newVolume);
        }
        else if (exhaustOpen && !intakeOpen)
        {
            // Exhaust stroke (open isobaric blowdown/expulsion)
            controlVolume.ChangeVolumeIsobaric(newVolume);
        }
        else
        {
            // Valve overlap / scavenging (both valves open)
            controlVolume.ChangeVolumeIsobaric(newVolume);
        }
    }

    public void UpdateDynamics(double crankShaftThrow)
    {
        // Exact static equilibrium: F_rod = F_piston / cos(gamma), T = F_rod * sin(pi - beta) * r
        piston.force = (controlVolume.pressure - 101325.0) * piston.area;
        double cosGamma = Math.Cos(connectingRod.gamma);
        torque = piston.force * (Math.Sin(Math.PI - connectingRod.beta) / cosGamma) * crankShaftThrow;
    }
}
