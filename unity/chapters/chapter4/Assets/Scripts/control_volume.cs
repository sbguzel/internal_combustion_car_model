using System;
using ThermodynamicModel;

public class ControlVolume
{
    public double temperature;
    public double pressure;
    public double volume;
    public double lastVolume;
    public double density;
    public double mass;
    public double internalEnergy;
    public double massOfSuckedAir;
    public double massFlowRate;

    private const double AtmosphericPressure = 101325.0; // Pa
    private const double AmbientTemperature = 300.0;     // K

    public ControlVolume()
    {
        // Initialize state variables
        temperature = AmbientTemperature;
        pressure = AtmosphericPressure;
        density = pressure / (IdealGasProperties.R_air * temperature);
    }

    public void InitializeVolume(double initialVolume)
    {
        volume = initialVolume;
        lastVolume = volume;
        mass = volume * density;
    }

    public void ChangeVolumeIsentropic(double newVolume)
    {
        // 1. Update volume
        lastVolume = volume;
        volume = newVolume;

        // 2. Find relative specific volume v_r at current temperature
        double specificVolume1 = A17.T_Vr(temperature);

        // 3. Scale v_r by volume ratio (isentropic process: v_r2 / v_r1 = V2 / V1)
        double specificVolume2 = Math.Max(0.1, specificVolume1 * (volume / lastVolume));

        // 4. Reverse-calculate new temperature from v_r2
        temperature = Math.Max(200.0, A17.Vr_T(specificVolume2));

        // 5. Update density (closed system: mass stays constant)
        density = mass / volume;

        // 6. Update pressure via Ideal Gas Law
        pressure = density * IdealGasProperties.R_air * temperature;
    }

    public void AddVolumeIsobaric(double newVolume)
    {
        // Current cylinder gas state
        density = pressure / (IdealGasProperties.R_air * temperature);
        mass = density * volume;
        internalEnergy = mass * A2.AirCp(temperature) * temperature;

        // Update volume
        lastVolume = volume;
        volume = newVolume;

        // Intake air properties
        double intakeAirTemperature = AmbientTemperature;
        double intakeAirPressure = AtmosphericPressure;
        double intakeAirDensity = intakeAirPressure / (IdealGasProperties.R_air * intakeAirTemperature);

        if (volume - lastVolume > 0)
        {
            // Fresh charge drawn into cylinder
            massOfSuckedAir = intakeAirDensity * (volume - lastVolume);

            // Mix enthalpy of incoming charge with residual cylinder gas
            double intakeAirInternalEnergy = massOfSuckedAir * A2.AirCp(intakeAirTemperature) * intakeAirTemperature;
            internalEnergy += intakeAirInternalEnergy;

            double weightedAverageSpecificHeat =
                (massOfSuckedAir * A2.AirCp(intakeAirTemperature) + mass * A2.AirCp(temperature))
                / (massOfSuckedAir + mass);

            mass += massOfSuckedAir;
            temperature = internalEnergy / (mass * weightedAverageSpecificHeat);

            density = mass / volume;
            pressure = density * IdealGasProperties.R_air * temperature;
        }
        else
        {
            // Slight backflow if intake valve remains open past BDC
            double massOfOutAir = density * (lastVolume - volume);
            mass = Math.Max(1e-9, mass - massOfOutAir);
            density = mass / volume;
            pressure = density * IdealGasProperties.R_air * temperature;
        }
    }

    public void ChangeVolumeIsobaric(double newVolume)
    {
        // Update volume
        lastVolume = volume;
        volume = newVolume;

        // Exhaust port opens to atmospheric pressure; recompute density & remaining mass immediately
        pressure = AtmosphericPressure;
        density = pressure / (IdealGasProperties.R_air * temperature);
        mass = density * volume;
    }

    public void IgniteFuelAirMixture(bool fuel)
    {
        if (!fuel) return;

        // Constant-volume combustion model: instantaneous heat release at TDC
        double afr = 14.3;
        double injectedFuelMass = mass / afr;
        double gasolineEnergyDensity = 46400.0; // kJ/kg
        double combustionEfficiency = 0.3;

        double heatRelease = gasolineEnergyDensity * injectedFuelMass * combustionEfficiency;

        double lastTemperature = temperature;
        temperature = A17.u_T(((A17.T_u(temperature) * mass) + heatRelease) / mass);
        pressure = pressure * (temperature / lastTemperature);
    }
}
