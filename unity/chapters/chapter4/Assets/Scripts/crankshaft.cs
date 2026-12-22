using System;

public class Crankshaft
{
    // System Parameters
    public double I;
    public double c;
    public double k = 0;
    public double extraI;
    public double staticTorque = 1.0; // Nm
    public double stiffnessK = 30.0;  // Tuning factor for smooth static friction
    // States
    public double theta = 12.0 * Math.PI;
    public double theta_dot = 0;
    public double theta_ddot = 0;
    public double moddedAngle = 0;
    // Derived Parameters
    public double throwLength;
    // Solver
    private StateSpaceSolver stateSpaceSolver;

    public Crankshaft(double inertia, double damping)
    {
        I = inertia;
        c = damping;
        extraI = 0;
    }

    public void CalculateThrowLength(double pistonVolume, double pistonArea)
    {
        throwLength = (pistonVolume / pistonArea) / 2.0;
    }

    public void AddInertia(double extraI)
    {
        this.extraI = extraI;
    }

    public void SetSolver(double dt)
    {
        double totalInertia = I + extraI;
        double[,] A = new double[,] { { 0, 1 }, { -k / totalInertia, -c / totalInertia } };
        double[,] B = new double[,] { { 0 }, { 1.0 / totalInertia } };
        double[,] C = new double[,] { { 1, 0 } };
        double[,] D = new double[,] { { 0 } };
        stateSpaceSolver = new StateSpaceSolver(A, B, C, D, dt);
        stateSpaceSolver.SetState(theta, theta_dot);
    }

    public void Dynamics(double inputTorque)
    {
        stateSpaceSolver.UpdateStates(GetNetTorque(theta_dot, inputTorque));
        theta = stateSpaceSolver.position;
        theta_dot = stateSpaceSolver.velocity;
        theta_ddot = stateSpaceSolver.acceleration;

        moddedAngle = theta % (4.0 * Math.PI);
        if (moddedAngle < 0) moddedAngle += 4.0 * Math.PI;
    }

    public double GetStaticFrictionTorque(double omega)
    {
        return staticTorque * Math.Tanh(stiffnessK * omega);
    }

    private double GetNetTorque(double omega, double totalApplied)
    {
        // Subtract smooth Coulomb static friction (viscous damping c*omega is handled inside A)
        return totalApplied - GetStaticFrictionTorque(omega);
    }
}
