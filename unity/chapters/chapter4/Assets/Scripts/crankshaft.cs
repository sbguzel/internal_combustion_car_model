using System;

public class Crankshaft
{
    // System Parameters
    public double I;
    public double c;
    public double k = 0;
    public double extraI;
    public double staticTorque = 1.0f; // Nm
    public double stiffnessK = 30.0f;  // Tuning factor for the "jump"
    // States
    public double theta = 12 * Math.PI;
    public double theta_dot = 0;
    public double theta_ddot = 0;
    public double moddedAngle = 0;
    // Derived Parameters
    public double throwLength;
    // Solver
    StateSpaceSolver stateSpaceSolver;

    public Crankshaft(double inertia, double damping)
    {
        I = inertia;
        c = damping;
        extraI = 0;
    }

    public void CalculateThrowLength(double pistonVolume, double pistonArea)
    {
        throwLength = (pistonVolume / pistonArea) / 2;
    }

    public void AddInertia(double extraI)
    {
        this.extraI = extraI;
    }

    public void SetSolver(double dt)
    {
        double[,] A = new double[,] { { 0, 1 }, { (-k / (I + extraI)), (-c / (I + extraI)) } };
        double[,] B = new double[,] { { 0 }, { (1 / (I + extraI)) } };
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
        moddedAngle = theta % (4 * Math.PI);
    }

    double GetNetTorque(double omega, double totalApplied)
    {
        // 1. Calculate Friction Torque using Sigmoid (tanh)
        // As omega moves away from 0, this quickly goes toward +staticTorque or -staticTorque
        double frictionTorque = staticTorque * System.Math.Tanh(stiffnessK * omega);
        
        // 2. Add Viscous Damping (b * omega)
        // frictionTorque += this.c * omega;

        // 3. The net torque is what's left over to move the crankshaft
        return totalApplied - frictionTorque;
    }
}
