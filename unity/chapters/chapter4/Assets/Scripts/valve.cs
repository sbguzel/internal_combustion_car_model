using System;

public class Valve
{
    // System Parameters (SI units)
    public double diameter;          // m
    public double mass;              // kg
    public double damping;           // N*s/m
    public double springCoefficient; // N/m
    public const double maxLift = 0.01;          // m (10 mm peak cam lift)
    public const double preload = 0.0001;        // m (seat preload in SI)
    private const double collisionEnergyLoss = 0.5;

    // States (SI units)
    public double position;          // m (including preload)
    public double lift;              // m (displacement from closed seat)
    public double velocity;          // m/s
    public double acceleration;      // m/s^2
    public double opening;           // m^2 (valve curtain flow area)
    public bool isOpen;

    // Input tracking
    private double input_last = preload;

    // Solver
    private StateSpaceSolver stateSpaceSolver;
    private double dt;

    public Valve(double diameter, double mass, double damping, double springCoefficient)
    {
        this.diameter = diameter;
        this.mass = mass;
        this.damping = damping;
        this.springCoefficient = springCoefficient;
    }

    public Valve(Valve other)
    {
        this.diameter = other.diameter;
        this.mass = other.mass;
        this.damping = other.damping;
        this.springCoefficient = other.springCoefficient;
    }

    public void SetSolver(double dt)
    {
        this.dt = dt;
        double[,] A = new double[,] { { 0, 1 }, { -springCoefficient / mass, -damping / mass } };
        double[,] B = new double[,] { { 0 }, { 1.0 / mass } };
        double[,] C = new double[,] { { 1, 0 } };
        double[,] D = new double[,] { { 0 } };
        stateSpaceSolver = new StateSpaceSolver(A, B, C, D, dt);
        stateSpaceSolver.SetState(preload, 0);
        position = preload;
        lift = 0;
        opening = 0;
        isOpen = false;
        input_last = preload;
    }

    public void Dynamics(double normalizedCamLobe)
    {
        double input = normalizedCamLobe * maxLift + preload;
        double input_dot = (input - input_last) / dt;

        stateSpaceSolver.UpdateStates(0);
        position = stateSpaceSolver.position;
        velocity = stateSpaceSolver.velocity;
        acceleration = stateSpaceSolver.acceleration;

        // Cam-follower contact / seat stop
        if (input - position > 1e-6)
        {
            stateSpaceSolver.SetState(input, input_dot * collisionEnergyLoss);
            position = stateSpaceSolver.position;
            velocity = stateSpaceSolver.velocity;
            acceleration = stateSpaceSolver.acceleration;
        }

        lift = Math.Max(0.0, position - preload);
        opening = Math.PI * diameter * lift;
        isOpen = opening > 1e-6;

        input_last = input;
    }
}
