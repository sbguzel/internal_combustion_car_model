using System;

public class Engine
{
    public Block block;
    public Crankshaft crankShaft;
    public Piston piston;
    public ConnectingRod connectingRod;
    public CylinderHead cylinderHead;
    public Flywheel flywheel;
    private readonly double compressionRatio;
    private readonly double internalComponentsInertia;
    public PistonAssembly[] pistonAssemblies;

    // Dyno
    public InertialDyno myDyno;
    public double dynoCutoffRpm = 8200.0;
    private bool recordDyno = false;

    public Engine(
        Block block,
        Crankshaft crankShaft,
        Piston piston,
        ConnectingRod connectingRod,
        CylinderHead cylinderHead,
        Flywheel flywheel,
        double compressionRatio,
        double internalComponentsInertia)
    {
        this.block = block;
        this.crankShaft = crankShaft;
        this.piston = piston;
        this.connectingRod = connectingRod;
        this.cylinderHead = cylinderHead;
        this.flywheel = flywheel;
        this.compressionRatio = compressionRatio;
        this.internalComponentsInertia = internalComponentsInertia;
    }

    public void InitializeParameters(double dt)
    {
        crankShaft.AddInertia(flywheel.inertia + internalComponentsInertia);
        crankShaft.SetSolver(dt);
        crankShaft.CalculateThrowLength(block.pistonVolume, piston.area);

        // Initialize independent piston assemblies with evenly spaced 4-stroke crank phases
        pistonAssemblies = new PistonAssembly[block.numberOfCylinders];
        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            double phaseOffset = (4.0 * Math.PI * i) / block.numberOfCylinders;
            pistonAssemblies[i] = new PistonAssembly(
                piston,
                connectingRod,
                crankShaft.throwLength,
                block.offset,
                phaseOffset,
                2.0 * Math.PI);
        }

        cylinderHead.SetCombustionChamberVolume(block.pistonVolume, compressionRatio);

        for (int i = 0; i < cylinderHead.intakeValves.Length; i++)
        {
            cylinderHead.intakeValves[i].SetSolver(dt);
        }
        for (int i = 0; i < cylinderHead.exhaustValves.Length; i++)
        {
            cylinderHead.exhaustValves[i].SetSolver(dt);
        }

        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            pistonAssemblies[i].UpdateKinematics(crankShaft.theta, crankShaft.throwLength, block.offset);
            pistonAssemblies[i].InitializeStates(cylinderHead.combustionChamberVolume);
        }

        myDyno = new InertialDyno(
            crankShaft.I + crankShaft.extraI,
            crankShaft.c,
            1.0 / dt,
            crankShaft.staticTorque,
            crankShaft.stiffnessK);
    }

    public void UpdatePhysics(double externalTorque, bool fuel)
    {
        // Sum torques from all cylinders + external (starter/load) torque
        double totalTorque = externalTorque;
        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            totalTorque += pistonAssemblies[i].torque;
        }

        // Update crankshaft rotational dynamics
        crankShaft.Dynamics(totalTorque);

        // Update camshaft angle & valve spring-mass-damper dynamics
        cylinderHead.camshaft.SetAngle(crankShaft.theta);
        cylinderHead.UpdateValveDynamics();

        // Update each cylinder's kinematics, thermodynamics, and crank torque
        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            var assembly = pistonAssemblies[i];
            assembly.UpdateKinematics(crankShaft.theta, crankShaft.throwLength, block.offset);

            double localCycleAngle = assembly.GetLocalCycleAngle(crankShaft.theta);
            bool inPowerWindow = localCycleAngle >= assembly.timingOfIgnition
                                 && localCycleAngle < assembly.timingOfIgnition + Math.PI
                                 && crankShaft.theta_dot > 0;

            if (inPowerWindow)
            {
                bool shouldSpark = !assembly.sparkOccurred;
                assembly.UpdateThermodynamics(cylinderHead, i, shouldSpark, fuel);
                // Start dyno logging once engine is firing under its own power (starter disengaged)
                if (fuel && shouldSpark && Math.Abs(externalTorque) < 1e-9)
                {
                    recordDyno = true;
                }
            }
            else
            {
                // Reset spark latch once the cylinder leaves the power stroke (e.g., intake/compression)
                if (localCycleAngle < assembly.timingOfIgnition)
                {
                    assembly.sparkOccurred = false;
                }
                assembly.UpdateThermodynamics(cylinderHead, i, false, fuel);
            }

            assembly.UpdateDynamics(crankShaft.throwLength);
        }

        if (recordDyno && !myDyno.resultCalculated)
        {
            double rpm = crankShaft.theta_dot * 60.0 / (2.0 * Math.PI);
            if (rpm > dynoCutoffRpm)
            {
                myDyno.CalculateDynoCurve();
            }
            else
            {
                myDyno.RecordStep(crankShaft.theta, crankShaft.theta_dot, crankShaft.theta_ddot);
            }
        }
    }
}
