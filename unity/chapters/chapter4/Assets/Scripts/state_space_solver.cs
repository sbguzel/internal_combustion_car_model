using System;

public class StateSpaceSolver
{
    public double[,] A { get; set; }
    public double[,] B { get; set; }
    public double[,] C { get; set; }
    public double[,] D { get; set; }

    // State scalars: x = [position, velocity]^T
    private double x0;
    private double x1;

    // Solver parameters
    private readonly double dt;

    // Outputs
    public double position;
    public double velocity;
    public double acceleration;

    public StateSpaceSolver(double[,] a, double[,] b, double[,] c, double[,] d, double dt)
    {
        A = a;
        B = b;
        C = c;
        D = d;
        this.dt = dt;
    }

    public void UpdateStates(double input)
    {
        // x_dot = A * x + B * u (scalar evaluation avoids per-step heap allocations at 10 kHz)
        double a00 = A[0, 0], a01 = A[0, 1];
        double a10 = A[1, 0], a11 = A[1, 1];
        double b0 = B[0, 0], b1 = B[1, 0];
        double d0 = D[0, 0];

        double x1Dot = a10 * x0 + a11 * x1 + b1 * input;

        // Semi-implicit (symplectic) Euler: update velocity first, then position
        x1 += x1Dot * dt;
        double x0Dot = a00 * x0 + a01 * x1 + b0 * input;
        x0 += x0Dot * dt;

        position = x0 + d0 * input;
        velocity = x1 + d0 * input;
        acceleration = x1Dot + d0 * input;
    }

    public void SetState(double position, double velocity)
    {
        x0 = position;
        x1 = velocity;

        this.position = position;
        this.velocity = velocity;
        this.acceleration = 0;
    }
}
