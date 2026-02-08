using System;

public class Engine
{
    public Block block;
    public Crankshaft crankShaft;
    public Piston piston;
    public ConnectingRod connectingRod;
    public CylinderHead cylinderHead;
    public Flywheel flywheel;
    double compressionRatio;
    double internalComponentsInertia;
    public PistonAssembly[] pistonAssemblies;
    //Dyno
    public InertialDyno myDyno;
    bool recordDyno = false;

    public Engine(Block block, Crankshaft crankShaft, Piston piston, ConnectingRod connectingRod, CylinderHead cylinderHead, Flywheel flywheel, double compressionRatio, double internalComponentsInertia)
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
        // Set up crankshaft solver
        crankShaft.SetSolver(dt);
        // Calculate crankshaft throw length based on engine size and number of cylinders
        crankShaft.CalculateThrowLength(block.pistonVolume, piston.area);
        // Initialize piston assemblies
        pistonAssemblies = new PistonAssembly[block.numberOfCylinders];
        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            pistonAssemblies[i] = new PistonAssembly(piston, connectingRod, crankShaft.throwLength, block.offset, 2 * Math.PI + (4 * Math.PI * i / block.numberOfCylinders));
        }
        // Set up cylinder head parameters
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
        }
        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            pistonAssemblies[i].InitializeStates(cylinderHead.combustionChamberVolume);
        }
        myDyno = new InertialDyno(crankShaft.I + crankShaft.extraI, crankShaft.c, 1.0/dt);
    }

    public void UpdatePhysics(double torque, bool fuel)
    {
        // Sum the torques from all piston assemblies to get total torque on crankshaft
        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            torque += pistonAssemblies[i].torque;
        }
        // Update crankshaft dynamics with total torque
        crankShaft.Dynamics(torque);
        // Update camshaft angle based on crankshaft angle
        cylinderHead.camshaft.SetAngle(crankShaft.theta);
        // Update valve dynamics based on camshaft position
        cylinderHead.UpdateValveDynamics();
        for (int i = 0; i < block.numberOfCylinders; i++)
        {
            // Update piston assembly states
            pistonAssemblies[i].UpdateKinematics(crankShaft.theta, crankShaft.throwLength, block.offset);
            if(crankShaft.moddedAngle > pistonAssemblies[i].timingOfIgnition && crankShaft.theta_dot > 0)
            {
                pistonAssemblies[i].UpdateThermodynamics(cylinderHead, i, true, fuel);
                recordDyno = true;
            }
            else
            {
                pistonAssemblies[i].sparkOccurred = false;
                pistonAssemblies[i].UpdateThermodynamics(cylinderHead, i, false, fuel);
            }
            pistonAssemblies[i].UpdateDynamics(crankShaft.throwLength);
        }

        if(recordDyno)
        {
            if(crankShaft.theta_dot * 60.0 / (2 * Math.PI) > 8200)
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