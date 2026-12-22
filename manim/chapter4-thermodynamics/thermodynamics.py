import math
import numpy as np
from manim import *

BURAK = "#01342B"
NEXT_CHAPTER_TOPIC = "fluid dynamics"
# Per-part (play_scale, wait_scale) calibrated to chapter4_speech.m4a
PART_PACE = {
    "Part1":  (1.30, 2.20),  # 00:00 - 00:35 (35.0s)
    "Part2":  (0.80, 0.55),  # 00:35 - 01:39 (64.0s)
    "Part3":  (1.00, 1.00),  # 01:39 - 02:41 (62.0s)
    "Part4":  (1.00, 0.90),  # 02:41 - 04:15 (94.0s)
    "Part4b": (1.10, 1.20),  # 04:15 - 04:50 (35.0s)
    "Part5":  (1.00, 0.95),  # 04:50 - 06:12 (82.0s)
    "Part6":  (1.00, 1.00),  # 06:12 - 06:40 (28.0s)
    "Part7":  (1.00, 1.00),  # 06:40 - 07:20 (40.0s)
}

# ---------------------------------------------------------------------------
# Exact Chapter 4 Engine & Table A-17 Model
# (Matches unity/chapters/chapter4/Assets/Scripts/thermodynamic_model.cs &
#  discreteModel.cs)
# ---------------------------------------------------------------------------
R_AIR = 287.052874           # J / (kg*K)
P_ATM = 101325.0             # Pa
T_AMBIENT = 300.0            # K
BORE = 0.08                  # m
PISTON_AREA = math.pi * (BORE / 2.0) ** 2
ENGINE_DISP = 0.00064842472  # m^3
STROKE = ENGINE_DISP / PISTON_AREA
CRANK_R = STROKE / 2.0       # 0.0645 m
ROD_L = 0.125                # m
COMP_RATIO = 8.0
V_CLEARANCE = ENGINE_DISP / (COMP_RATIO - 1.0)
V_MAX = V_CLEARANCE + ENGINE_DISP
TDC_Y = ROD_L + CRANK_R

AFR = 14.3
GASOLINE_LHV = 46400.0       # kJ / kg
COMBUSTION_EFF = 0.30
Q_IN_PER_KG = GASOLINE_LHV * (1.0 / AFR) * COMBUSTION_EFF


def a17_T_to_u(T: float) -> float:
    return ((250.0 * T + 18260.0) / 1073.0) ** 1.201489847410789


def a17_u_to_T(u: float) -> float:
    return 4.292 * (u ** 0.8323) - 73.04


def a17_T_to_Vr(T: float) -> float:
    if T <= 621.397:
        return 4419870000.0 / ((T + 27.3) ** 2.724053391446472)
    return (2.18533 * 10e12) / ((T + 287.6) ** 3.838771593090211)


def a17_Vr_to_T(Vr: float) -> float:
    if Vr >= 96.6623:
        term = (Vr / 10.0) ** 0.3671
        return ((1491.87 - 27.3 * term) / term) + (-0.009218 * (Vr ** -0.3667))
    term = Vr ** 0.2605
    return ((2985.0 - 287.6 * term) / term) + (-0.001028 * (Vr ** -0.26))


def piston_y_phys(theta: float) -> float:
    return math.sqrt(ROD_L ** 2 - (CRANK_R * math.sin(theta)) ** 2) + CRANK_R * math.cos(theta)


def cylinder_volume(theta: float) -> float:
    return PISTON_AREA * (TDC_Y - piston_y_phys(theta)) + V_CLEARANCE


def cam_lobe(theta: float, phase_shift: float = 0.0) -> float:
    cam_ang = (0.5 * theta + phase_shift) % (2.0 * math.pi)
    return math.exp(-((2.0 * cam_ang - math.pi / 2.0) ** 4))


M_AIR = P_ATM * V_MAX / (R_AIR * T_AMBIENT)
T1, P1 = T_AMBIENT, P_ATM
VR1 = a17_T_to_Vr(T1)
T2 = a17_Vr_to_T(VR1 * (V_CLEARANCE / V_MAX))
P2 = (M_AIR / V_CLEARANCE) * R_AIR * T2
T3 = a17_u_to_T(a17_T_to_u(T2) + Q_IN_PER_KG)
P3 = P2 * (T3 / T2)
VR3 = a17_T_to_Vr(T3)
T4 = a17_Vr_to_T(VR3 * (V_MAX / V_CLEARANCE))
P4 = (M_AIR / V_MAX) * R_AIR * T4


def cycle_state(theta: float, ignited: bool = True, combusting: bool = False):
    th = theta % (4.0 * math.pi)
    V = cylinder_volume(th)
    V_cc = V * 1e6

    if combusting:
        return V_CLEARANCE * 1e6, P3 / 1e5, T3, "Combustion", "Closed - Isometric"
    if th < math.pi:
        return V_cc, P_ATM / 1e5, T_AMBIENT, "Intake", "Open - Isobaric"
    elif th < 2.0 * math.pi or (abs(th - 2.0 * math.pi) < 1e-6 and not ignited):
        T = a17_Vr_to_T(VR1 * (V / V_MAX))
        P = (M_AIR / V) * R_AIR * T
        return V_cc, P / 1e5, T, "Compression", "Closed - Isentropic"
    elif th < 3.0 * math.pi:
        T = a17_Vr_to_T(VR3 * (V / V_CLEARANCE))
        P = (M_AIR / V) * R_AIR * T
        return V_cc, P / 1e5, T, "Power", "Closed - Isentropic"
    else:
        return V_cc, P_ATM / 1e5, T4, "Exhaust", "Open - Isobaric"


def temp_to_hex(T: float) -> str:
    """Matches Unity ColorTemperature.TempToColor(T)."""
    t_white, t_blue, t_red = 300.0, 200.0, 1900.0
    if T < t_white:
        f = max(0.0, min(1.0, (T - t_blue) / (t_white - t_blue)))
        r, g, b = f, f, 1.0
    else:
        f = max(0.0, min(1.0, (T - t_white) / (t_red - t_white)))
        r, g, b = 1.0, 1.0 - 0.88 * f, 1.0 - 0.95 * f
    return "#{:02x}{:02x}{:02x}".format(int(r * 255), int(g * 255), int(b * 255))


# ---------------------------------------------------------------------------
# Base Scene matching Chapters I-III exact visual language & math pedagogy
# ---------------------------------------------------------------------------
class Chapter4Base(Scene):
    _audio_sync = False

    def _set_pace(self, part_key: str):
        self._play_scale, self._wait_scale = PART_PACE.get(part_key, (1.10, 1.10))

    def _raw_play(self, *args, run_time=1.0, **kwargs):
        fps = config.frame_rate
        n = max(1, int(round(run_time * fps)))
        self._frames += n
        self._t = self._frames / fps
        return super().play(*args, run_time=(n - 0.1) / fps, **kwargs)

    def _raw_wait(self, duration=1.0, *args, **kwargs):
        fps = config.frame_rate
        n = int(round(duration * fps))
        if n > 0:
            self._frames += n
            self._t = self._frames / fps
            rt = (n + 0.1) / fps
            return super().play(Wait(run_time=rt, frozen_frame=True), run_time=rt)

    def _sync_to(self, target_sec: float, label: str = ""):
        """Pad with exact wait so the next beat lands on chapter4_speech.m4a timestamp."""
        if not getattr(self, "_audio_sync", False):
            return
        rem = target_sec - self._t
        if rem > 0.02:
            self._raw_wait(rem)
        elif rem < -0.25:
            print(f"[SYNC WARN] {label} overshot target {target_sec:.2f}s (at {self._t:.2f}s, +{-rem:.2f}s)")

    def _at(self, target_sec: float, label: str = ""):
        """Sync cursor to exact audio timestamp target_sec (no-op in standalone scenes)."""
        self._sync_to(target_sec, label)

    def _do(self, *args, run_time=1.0, **kwargs):
        """Play animation with exact unscaled run_time in audio-sync mode."""
        if getattr(self, "_audio_sync", False):
            return self._raw_play(*args, run_time=run_time, **kwargs)
        return self.play(*args, run_time=run_time, **kwargs)

    def _pause(self, duration=0.5):
        """Wait only in standalone (non-audio-synced) renders."""
        if not getattr(self, "_audio_sync", False):
            self.wait(duration)

    def _play_section_title(self, tex_mob, hold: float = 0.8):
        """Crisp unscaled section title card (~2.0s total) so titles never drag."""
        self._raw_play(FadeIn(tex_mob), run_time=0.5)
        self._raw_wait(hold)
        self._raw_play(FadeOut(tex_mob), run_time=0.5)
        self._raw_wait(0.2)

    def play(self, *args, run_time=None, **kwargs):
        ps = getattr(self, "_play_scale", 1.10)
        scaled_rt = (1.0 if run_time is None else run_time) * ps
        return self._raw_play(*args, run_time=scaled_rt, **kwargs)

    def wait(self, duration=1.0, *args, **kwargs):
        ws = getattr(self, "_wait_scale", 1.10)
        return self._raw_wait(duration * ws, *args, **kwargs)

    def setup(self):
        self._frames = 0
        self._t = 0.0
        self._play_scale, self._wait_scale = 1.10, 1.10
        self.camera.background_color = BURAK
        # Persistent top-row green-boxed notes (exact Chapters 1-3 motif)
        self.note_bb = None         # box1: Thermodynamics Black Box (UL)
        self.note_first_law = None  # box2: Delta U = Q - W
        self.note_ideal_gas = None  # box3: P = rho * R * T
        self.note_isentropic = None # box4: v_r2 = v_r1 * (V_2 / V_1)
        self.note_combustion = None # box5: u_3 = u_2 + Q_in / m

    # ---- Builders for exact top-bar green notes ---------------------------
    def _build_note_bb(self):
        box = Rectangle(width=3.6, height=1.6).set_stroke(color=WHITE, width=2)
        txt = Text("Thermodynamics").scale(0.75).move_to(box.get_center())
        blk = VGroup(box, txt)
        in_txt = MathTex(r"V,\, \text{Valves}").scale(0.85).next_to(blk, LEFT, buff=1.1)
        in_arr = Arrow(in_txt.get_right(), box.get_left(), buff=SMALL_BUFF)
        out_txt = MathTex(r"P,\, T").scale(0.85).next_to(blk, RIGHT, buff=1.1)
        out_arr = Arrow(box.get_right(), out_txt.get_left(), buff=SMALL_BUFF)
        inner = VGroup(in_txt, in_arr, blk, out_arr, out_txt).scale(0.42).to_corner(UL, buff=0.25)
        border = SurroundingRectangle(inner, buff=SMALL_BUFF * 0.7).set_stroke(color=GREEN, width=1)
        return VGroup(inner, border)

    def _build_note_first_law(self):
        eq = MathTex(r"\Delta U", "=", "Q", "-", "W").scale(0.78)
        eq.next_to(self.note_bb, RIGHT, buff=0.32)
        eq.set_y(self.note_bb.get_y())
        border = SurroundingRectangle(eq, buff=SMALL_BUFF * 0.7).set_stroke(color=GREEN, width=1)
        return VGroup(eq, border)

    def _build_note_ideal_gas(self):
        eq = MathTex("P", "=", r"\rho", r"\cdot", "R", r"\cdot", "T").scale(0.76)
        eq.next_to(self.note_first_law, RIGHT, buff=0.32)
        eq.set_y(self.note_bb.get_y())
        border = SurroundingRectangle(eq, buff=SMALL_BUFF * 0.7).set_stroke(color=GREEN, width=1)
        return VGroup(eq, border)

    def _build_note_isentropic(self):
        eq = MathTex(r"v_{r2}", "=", r"v_{r1}", r"\cdot \frac{V_2}{V_1}").scale(0.68)
        eq.next_to(self.note_ideal_gas, RIGHT, buff=0.32)
        eq.set_y(self.note_bb.get_y())
        border = SurroundingRectangle(eq, buff=SMALL_BUFF * 0.7).set_stroke(color=GREEN, width=1)
        return VGroup(eq, border)

    def _build_note_combustion(self):
        eq = MathTex(r"u_3", "=", r"u_2", "+", r"\frac{Q_{\mathrm{in}}}{m}").scale(0.68)
        eq.next_to(self.note_isentropic, RIGHT, buff=0.32)
        eq.set_y(self.note_bb.get_y())
        border = SurroundingRectangle(eq, buff=SMALL_BUFF * 0.7).set_stroke(color=GREEN, width=1)
        return VGroup(eq, border)

    def _ensure_notes(self, n=0):
        """Instant helper so standalone Part scenes start with the expected top notes."""
        if n >= 1 and self.note_bb is None:
            self.note_bb = self._build_note_bb()
            self.add(self.note_bb)
        if n >= 2 and self.note_first_law is None:
            self.note_first_law = self._build_note_first_law()
            self.add(self.note_first_law)
        if n >= 3 and self.note_ideal_gas is None:
            self.note_ideal_gas = self._build_note_ideal_gas()
            self.add(self.note_ideal_gas)
        if n >= 4 and self.note_isentropic is None:
            self.note_isentropic = self._build_note_isentropic()
            self.add(self.note_isentropic)
        if n >= 5 and self.note_combustion is None:
            self.note_combustion = self._build_note_combustion()
            self.add(self.note_combustion)

    # =======================================================================
    # PART 1: Chapter IV Title & Closing the Engine Black-Box Loop
    # (Direct continuation of Chapter 3 camshaft.py lines 11-94)
    # =======================================================================
    def play_intro_and_blackbox(self):
        # 00:00.6 - 00:02.7: "Hey, today I want to talk about thermodynamics."
        chapterNumber = Tex("CHAPTER IV").scale(3)
        chapterText = Tex("thermodynamics").scale(1)
        chapter = VGroup(chapterNumber, chapterText).arrange(3 * DOWN)
        self._raw_play(FadeIn(chapter[0]), run_time=0.6)
        self._raw_play(FadeIn(chapter[1]), run_time=0.5)
        self._raw_wait(1.3)
        self._raw_play(FadeOut(chapter), run_time=0.6)

        self._set_pace("Part1")

        # Recap Chapters 1, 2, 3 black boxes (matching camshaft.py exactly)
        crankshaftBox = Rectangle(width=4, height=2).set_stroke(color=WHITE, width=2)
        crankshaftText = Text("Crankshaft")
        crankshaftBlock = VGroup(crankshaftBox, crankshaftText)
        thetaText = MathTex(r"\theta")
        thetaDotText = MathTex(r"\dot{\theta}")
        thetaDotDotText = MathTex(r"\ddot{\theta}")
        crankshaftOutLine = Line(crankshaftBox.get_right(), crankshaftBox.get_right() + 1.8 * RIGHT)
        crankshaftState = VGroup(thetaText, thetaDotText, thetaDotDotText).arrange(RIGHT).scale(0.75).next_to(crankshaftOutLine, UP)
        crankshaftGroup = VGroup(crankshaftBlock, crankshaftOutLine, crankshaftState).scale(0.55).move_to(4.1 * LEFT + 0.5 * UP)

        sliderCrankBox = Rectangle(width=4, height=2).set_stroke(color=WHITE, width=2)
        sliderCrankText = Text("Slider-Crank").scale(0.85)
        sliderCrankBlock = VGroup(sliderCrankBox, sliderCrankText).scale(0.55).move_to(0.15 * LEFT + 1.6 * UP)

        valvetrainBox = Rectangle(width=4, height=2).set_stroke(color=WHITE, width=2)
        valvetrainText = Text("Valvetrain").scale(0.85)
        valvetrainBlock = VGroup(valvetrainBox, valvetrainText).scale(0.55).move_to(0.15 * LEFT + 0.6 * DOWN)

        branchPt = crankshaftOutLine.get_end()
        vert1 = Line(branchPt, np.array([branchPt[0], sliderCrankBlock.get_y(), 0]))
        arr1 = Arrow(vert1.get_end(), sliderCrankBlock.get_left(), buff=0.05, max_tip_length_to_length_ratio=0.14)
        bendedArrow1 = VGroup(vert1, arr1)

        vert2 = Line(branchPt, np.array([branchPt[0], valvetrainBlock.get_y(), 0]))
        arr2 = Arrow(vert2.get_end(), valvetrainBlock.get_left(), buff=0.05, max_tip_length_to_length_ratio=0.14)
        bendedArrow2 = VGroup(vert2, arr2)

        # 00:03.4: "In the first chapter, we modeled the crankshaft."
        self._at(3.4, "P1_ch1_crank")
        self._do(FadeIn(crankshaftGroup), run_time=1.0)
        self._pause(0.5)

        # 00:06.0: "In the second chapter, we used it to find the piston position."
        self._at(6.0, "P1_ch2_slider")
        self._do(FadeIn(sliderCrankBlock), Create(bendedArrow1), run_time=1.1)
        self._pause(0.4)

        # 00:09.7: "And in the last chapter, we added the camshaft and valves."
        self._at(9.7, "P1_ch3_valves")
        self._do(FadeIn(valvetrainBlock), Create(bendedArrow2), run_time=1.1)
        self._pause(0.6)

        # 00:13.5 - 00:17.7: "Right now, our engine is just a passive mechanism..."
        # Add Chapter 4: Thermodynamics Black Box
        thermoBox = Rectangle(width=4.4, height=2).set_stroke(color=WHITE, width=2)
        thermoText = Text("Thermodynamics").scale(0.75)
        thermoBlock = VGroup(thermoBox, thermoText).scale(0.55).move_to(4.2 * RIGHT + 0.5 * UP)

        joinX = (sliderCrankBlock.get_right()[0] + thermoBlock.get_left()[0]) / 2.0
        inTop = thermoBlock.get_left() + 0.28 * UP
        inBot = thermoBlock.get_left() + 0.28 * DOWN

        outSlider = VGroup(
            Line(sliderCrankBlock.get_right(), np.array([joinX, sliderCrankBlock.get_y(), 0])),
            Line(np.array([joinX, sliderCrankBlock.get_y(), 0]), np.array([joinX, inTop[1], 0])),
            Arrow(np.array([joinX, inTop[1], 0]), inTop, buff=0.05, max_tip_length_to_length_ratio=0.16),
        )
        volLbl = Text("Volume").scale(0.38).next_to(outSlider[0], UP, buff=0.1).shift(0.2 * RIGHT)

        outValve = VGroup(
            Line(valvetrainBlock.get_right(), np.array([joinX, valvetrainBlock.get_y(), 0])),
            Line(np.array([joinX, valvetrainBlock.get_y(), 0]), np.array([joinX, inBot[1], 0])),
            Arrow(np.array([joinX, inBot[1], 0]), inBot, buff=0.05, max_tip_length_to_length_ratio=0.16),
        )
        valveLbl = Text("Valves").scale(0.38).next_to(outValve[0], DOWN, buff=0.1).shift(0.15 * RIGHT)

        outPT = MathTex(r"P,\;T").scale(0.72).set_color(YELLOW).next_to(thermoBlock, DOWN, buff=0.25)

        # 00:18.3: "So we need to close the loop."
        self._at(18.3, "P1_thermo_box")
        self._do(FadeIn(thermoBlock), run_time=0.8)

        # 00:20.0: "If we simplify the black box model, we want a block..."
        self._at(20.5, "P1_thermo_circum")
        self._do(Circumscribe(thermoBlock, buff=0), run_time=0.9)

        # 00:23.5: "...takes the cylinder volume..."
        self._at(23.5, "P1_in_volume")
        self._do(Create(outSlider), FadeIn(volLbl), volLbl.animate.set_color(YELLOW), run_time=0.9)

        # 00:25.0: "...and the valve states as inputs..."
        self._at(25.0, "P1_in_valves")
        self._do(volLbl.animate.set_color(WHITE), Create(outValve), FadeIn(valveLbl), valveLbl.animate.set_color(YELLOW), run_time=0.9)

        # 00:27.3: "...and gives us pressure and temperature as outputs."
        self._at(27.3, "P1_out_PT")
        self._do(valveLbl.animate.set_color(WHITE), FadeIn(outPT, shift=0.2 * DOWN), run_time=0.9)
        self._pause(0.4)

        # 00:30.6: "That pressure pushes the piston, creates torque, and goes right back into crankshaft."
        fbY = -2.2
        p0 = thermoBlock.get_bottom()
        p1 = np.array([p0[0], fbY, 0])
        p2 = np.array([crankshaftBlock.get_left()[0] - 0.75, fbY, 0])
        p3 = np.array([crankshaftBlock.get_left()[0] - 0.75, crankshaftBlock.get_y(), 0])
        p4 = crankshaftBlock.get_left()
        feedbackLine = VGroup(
            Line(p0, p1),
            Line(p1, p2),
            Line(p2, p3),
            Arrow(p3, p4, buff=0.05, max_tip_length_to_length_ratio=0.22),
        ).set_color(YELLOW)
        torqueLbl = Text("Pressure  ->  Force  ->  Torque").scale(0.48).set_color(YELLOW).next_to(feedbackLine[1], DOWN, buff=0.18)

        self._at(30.5, "P1_feedback")
        self._do(FadeOut(outPT), Create(feedbackLine), FadeIn(torqueLbl), run_time=2.5)
        self._pause(0.8)

        # 00:33.5 -> 00:35.5: Pin Thermodynamics Black Box into UL green note box1
        allPrev = VGroup(
            crankshaftGroup, sliderCrankBlock, valvetrainBlock,
            bendedArrow1, bendedArrow2, outSlider, outValve,
            volLbl, valveLbl, feedbackLine, torqueLbl, thermoBlock,
        )
        note_bb = self._build_note_bb()
        self._at(33.5, "P1_pin_note")
        self._do(ReplacementTransform(allPrev, note_bb[0]), run_time=0.9)
        self._do(Create(note_bb[1]), run_time=0.6)
        self.note_bb = note_bb
        self._pause(0.8)

    # =======================================================================
    # PART 2: First Law of Thermodynamics, Ideal Gas Law & Variable Properties
    # (Uses Ch. 1 term-by-term YELLOW highlight + explanation style)
    # =======================================================================
    def play_first_law_and_ideal_gas(self):
        self._set_pace("Part2")
        self._ensure_notes(1)

        # 00:35.8: "Let's start with the first law of thermodynamics."
        self._at(35.8, "P2_title")
        self._play_section_title(Tex(r"First\, Law\, of\, Thermodynamics", font_size=75), hold=1.1)

        # 00:38.6: "It basically says that energy is always conserved."
        firstLawTex = MathTex(r"\Delta U", "=", "Q", "-", "W").scale(1.5)
        self._at(38.6, "P2_fl_write")
        self._do(Write(firstLawTex), run_time=1.1)
        self._pause(0.8)

        firstLawExplain = VGroup(
            Tex("Change in Internal Energy"),
            Tex("Heat Added"),
            Tex("Mechanical Work"),
        ).scale(1.1).set_color(YELLOW).next_to(firstLawTex, 1.5 * DOWN)

        # 00:42.5: "The change in internal energy of the gas inside the cylinder"
        # 00:45.8: "equals the heat we add from burning fuel"
        # 00:48.2: "minus the mechanical work done on the piston."
        fl_cues = [(0, 42.4, 45.3), (2, 45.8, 47.8), (4, 48.2, 49.8)]
        for k, (idx, t_on, t_off) in enumerate(fl_cues):
            self._at(t_on, f"P2_fl_on_{k}")
            self._do(firstLawTex[idx].animate.set_color(YELLOW), FadeIn(firstLawExplain[k]), run_time=0.35)
            self._at(t_off, f"P2_fl_off_{k}")
            self._pause(0.8)
            self._do(firstLawTex[idx].animate.set_color(WHITE), FadeOut(firstLawExplain[k]), run_time=0.3)

        # 00:50.2: Note First Law in green box2
        note_fl = self._build_note_first_law()
        self._at(50.2, "P2_fl_pin")
        self._do(ReplacementTransform(firstLawTex, note_fl[0]), run_time=0.5)
        self._do(Create(note_fl[1]), run_time=0.4)
        self.note_first_law = note_fl
        self._pause(0.8)

        # 00:51.1: "Now, our first assumption is treating air and the fuel mixture as an ideal gas..."
        idealGasTex = MathTex("P", r"\cdot", "V", "=", "m", r"\cdot", "R", r"\cdot", "T").scale(1.3)
        self._at(54.0, "P2_ig_write")
        self._do(Write(idealGasTex), run_time=1.2)
        self._pause(0.8)

        igExplain = VGroup(
            Tex("Pressure"),
            Tex("Volume"),
            Tex("Mass"),
            Tex("Specific Gas Constant"),
            Tex("Temperature"),
        ).scale(1.05).set_color(YELLOW).next_to(idealGasTex, 1.5 * DOWN)

        # Exact word-synced highlights during 01:01.3 - 01:06.4:
        # "We start with pressure (61.8) times volume (62.6) equals mass (63.5)
        #  times the gas constant (64.4) times temperature (65.5)."
        ig_cues = [
            (0, 61.7, 62.35),
            (2, 62.6, 63.25),
            (4, 63.5, 64.15),
            (6, 64.4, 65.25),
            (8, 65.5, 66.35),
        ]
        for k, (idx, t_on, t_off) in enumerate(ig_cues):
            self._at(t_on, f"P2_ig_on_{k}")
            self._do(idealGasTex[idx].animate.set_color(YELLOW), FadeIn(igExplain[k]), run_time=0.22)
            self._at(t_off, f"P2_ig_off_{k}")
            self._pause(0.55)
            self._do(idealGasTex[idx].animate.set_color(WHITE), FadeOut(igExplain[k]), run_time=0.2)

        # 01:06.9: "If we divide both sides by volume,"
        igStep2 = MathTex("P", "=", r"\frac{m}{V}", r"\cdot", "R", r"\cdot", "T").scale(1.3)
        self._at(66.85, "P2_ig_divV")
        self._do(TransformMatchingShapes(idealGasTex, igStep2), run_time=0.8)
        self._pause(0.6)

        # 01:08.3: "mass over volume is just density."
        self._at(68.2, "P2_ig_rho")
        rhoSub = MathTex(r"\rho = \frac{m}{V}").set_color(YELLOW).next_to(igStep2, 1.5 * DOWN)
        self._do(igStep2[2].animate.set_color(YELLOW), FadeIn(rhoSub), run_time=0.6)
        self._pause(0.7)

        # 01:10.7: "So pressure equals density times the gas constant times temperature."
        igStep3 = MathTex("P", "=", r"\rho", r"\cdot", "R", r"\cdot", "T").scale(1.3)
        self._at(70.7, "P2_ig_final")
        self._do(TransformMatchingTex(igStep2, igStep3), FadeOut(rhoSub, shift=UP), run_time=0.9)
        self._pause(0.6)

        # 01:13.8: Note Ideal Gas Law in green box3
        note_ig = self._build_note_ideal_gas()
        self._at(73.8, "P2_ig_pin")
        self._do(ReplacementTransform(igStep3, note_ig[0]), run_time=0.6)
        self._do(Create(note_ig[1]), run_time=0.5)
        self.note_ideal_gas = note_ig
        self._pause(0.8)

        # Constant specific heat vs Real Air (Table A-17) + Error (%) graph
        def err_pct_fn(T: float) -> float:
            u_real = a17_T_to_u(T)
            u_const = 0.718 * T
            return abs(u_real - u_const) / u_real * 100.0

        ax_u = Axes(
            x_range=[300, 2200, 600],
            y_range=[0, 2000, 500],
            x_length=5.4,
            y_length=3.5,
            axis_config={"include_tip": False},
        ).move_to(3.35 * LEFT + 0.75 * DOWN)
        x_lbl_u = MathTex(r"T\;(K)").scale(0.68).next_to(ax_u.x_axis, DOWN, buff=0.18)
        y_lbl_u = MathTex(r"u\;(kJ/kg)").scale(0.68).next_to(ax_u.y_axis, UP, buff=0.15)

        curve_const = DashedVMobject(
            ax_u.plot(lambda T: 0.718 * T, x_range=[300, 2100], color=WHITE),
            num_dashes=22,
        )
        curve_real = ax_u.plot(lambda T: a17_T_to_u(T), x_range=[300, 2100], color=MAROON, stroke_width=4)

        lbl_const = Text("Constant c_v", font_size=18, color=WHITE).next_to(ax_u.c2p(1700, 0.718 * 1700), DR, buff=0.12)
        lbl_real = MathTex(r"u(T)").scale(0.7).set_color(MAROON).next_to(ax_u.c2p(1750, a17_T_to_u(1750)), UL, buff=0.12)

        ax_err = Axes(
            x_range=[300, 2200, 600],
            y_range=[0, 20, 5],
            x_length=5.4,
            y_length=3.5,
            axis_config={"include_tip": False},
            y_axis_config={"numbers_to_include": [5, 10, 15, 20]},
        ).move_to(3.35 * RIGHT + 0.75 * DOWN)
        x_lbl_err = MathTex(r"T\;(K)").scale(0.68).next_to(ax_err.x_axis, DOWN, buff=0.18)
        y_lbl_err = MathTex(r"\text{Error}\;(\%)").scale(0.68).set_color(YELLOW).next_to(ax_err.y_axis, UP, buff=0.15)
        curve_err = ax_err.plot(err_pct_fn, x_range=[300, 2100], color=YELLOW, stroke_width=4)

        t_track = ValueTracker(300.0)
        dot_const = always_redraw(lambda: Dot(ax_u.c2p(t_track.get_value(), 0.718 * t_track.get_value()), color=WHITE))
        dot_real = always_redraw(lambda: Dot(ax_u.c2p(t_track.get_value(), a17_T_to_u(t_track.get_value())), color=YELLOW))
        dot_err = always_redraw(lambda: Dot(ax_err.c2p(t_track.get_value(), err_pct_fn(t_track.get_value())), color=YELLOW))
        gap_line = always_redraw(lambda: Line(
            ax_u.c2p(t_track.get_value(), 0.718 * t_track.get_value()),
            ax_u.c2p(t_track.get_value(), a17_T_to_u(t_track.get_value())),
            color=YELLOW,
            stroke_width=3,
        ))
        temp_readout = always_redraw(lambda: Text(
            f"T = {t_track.get_value():4.0f} K     |     Error = {err_pct_fn(t_track.get_value()):4.1f} %",
            font="Monospace",
            font_size=24,
            color=YELLOW,
        ).move_to(1.85 * UP))

        # 01:15.8: "The second thing is, inside an engine, temperatures swing from 300 K to over 2000 K."
        self._at(75.8, "P2_err_axes")
        self._do(FadeIn(ax_u, x_lbl_u, y_lbl_u, ax_err, x_lbl_err, y_lbl_err), run_time=0.9)
        self._do(Create(curve_const), FadeIn(lbl_const), run_time=0.9)
        self._do(Create(curve_real), FadeIn(lbl_real), Create(curve_err), run_time=1.1)
        self.add(gap_line, dot_const, dot_real, dot_err, temp_readout)

        # 01:22.7: "If we just assume a constant specific heat, the error keeps growing... reaches around 15%..."
        self._at(82.7, "P2_err_sweep")
        self._do(t_track.animate.set_value(2050.0), run_time=8.8, rate_func=linear)
        self._pause(1.5)

        # 01:38.2: Fade out before Control Volume (01:39.4)
        self._at(98.2, "P2_err_out")
        self._do(FadeOut(
            ax_u, x_lbl_u, y_lbl_u, ax_err, x_lbl_err, y_lbl_err,
            curve_const, curve_real, curve_err, lbl_const, lbl_real,
            gap_line, dot_const, dot_real, dot_err, temp_readout,
        ), run_time=0.8)
        self._pause(0.5)

    # =======================================================================
    # PART 3: Control Volume — System Types & 5 Thermodynamic Processes
    # (Minimalist whiteboard transforms + evolving the user's starter P-V scene)
    # =======================================================================
    def play_control_volume_and_processes(self):
        self._set_pace("Part3")
        self._ensure_notes(3)

        # 01:39.4: "Before writing the equations, we need to define our control volume."
        self._at(99.4, "P3_title")
        self._play_section_title(Tex(r"Control\, Volume", font_size=90), hold=1.2)

        # --- 3A: Side-by-side Open, Closed, and Isolated Systems ---
        def make_system_card(name: str, stroke_tag: str, mass_ok: bool, energy_ok: bool, x_pos: float, dashed=False, double_wall=False):
            outer = Rectangle(width=2.7, height=2.0).set_stroke(color=WHITE, width=2.5)
            if dashed:
                outer = DashedVMobject(outer, num_dashes=26).set_stroke(color=TEAL_B, width=2.5)
            elif double_wall:
                inner = Rectangle(width=2.42, height=1.72).set_stroke(color=GRAY_A, width=2.0)
                outer = VGroup(outer.set_stroke(color=GRAY_A, width=2.5), inner)
            else:
                outer.set_stroke(color=WHITE, width=2.5)
            outer.move_to(np.array([x_pos, -0.2, 0]))

            title = Text(name, font_size=24).next_to(outer, UP, buff=0.25)
            sub = Tex(stroke_tag).scale(0.65).set_color(YELLOW).next_to(outer, DOWN, buff=0.25)

            m_start = outer.get_left() + 0.65 * LEFT + 0.35 * UP
            m_end = outer.get_left() + (0.65 * RIGHT if mass_ok else -0.08 * RIGHT) + 0.35 * UP
            m_arr = Arrow(m_start, m_end, buff=0, color=BLUE_B, stroke_width=3.5, tip_length=0.16)
            m_lbl = Tex("Mass").scale(0.55).set_color(BLUE_B).next_to(m_arr, UP, buff=0.06)
            m_grp = VGroup(m_arr, m_lbl)
            if not mass_ok:
                m_grp.add(Cross(scale_factor=0.16, stroke_color=RED, stroke_width=4).move_to(outer.get_left() + 0.35 * UP))

            e_start = outer.get_right() + 0.65 * RIGHT + 0.35 * DOWN
            e_end = outer.get_right() + (-0.65 * RIGHT if energy_ok else 0.08 * RIGHT) + 0.35 * DOWN
            e_arr = Arrow(e_start, e_end, buff=0, color=YELLOW, stroke_width=3.5, tip_length=0.16)
            e_lbl = Tex("Energy").scale(0.55).set_color(YELLOW).next_to(e_arr, DOWN, buff=0.06)
            e_grp = VGroup(e_arr, e_lbl)
            if not energy_ok:
                e_grp.add(Cross(scale_factor=0.16, stroke_color=RED, stroke_width=4).move_to(outer.get_right() + 0.35 * DOWN))

            return VGroup(outer, title, sub, m_grp, e_grp)

        card_open = make_system_card("Open System", "Intake / Exhaust", True, True, -4.4, dashed=True)
        card_closed = make_system_card("Closed System", "Compression / Power", False, True, 0.0)
        card_iso = make_system_card("Isolated System", "No Transfer", False, False, 4.4, double_wall=True)

        # 01:45.0: Open System ("In an open system, both mass and energy... like during intake and exhaust")
        self._at(105.0, "P3_open_box")
        self._do(FadeIn(card_open[0], card_open[1]), run_time=0.5)
        self._at(106.2, "P3_open_arrows")
        self._do(FadeIn(card_open[3], card_open[4]), run_time=0.6)
        self._at(108.7, "P3_open_sub")
        self._do(FadeIn(card_open[2]), run_time=0.5)
        self._pause(0.5)

        # 01:51.9: Closed System ("In a closed system, mass cannot cross, only energy... compression and power")
        self._at(111.9, "P3_closed_box")
        self._do(FadeIn(card_closed[0], card_closed[1]), run_time=0.5)
        self._at(113.1, "P3_closed_arrows")
        self._do(FadeIn(card_closed[3], card_closed[4]), run_time=0.6)
        self._at(115.7, "P3_closed_sub")
        self._do(FadeIn(card_closed[2]), run_time=0.5)
        self._pause(0.5)

        # 01:58.4: Isolated System ("And in an isolated system, neither mass nor energy can cross.")
        self._at(118.4, "P3_iso_box")
        self._do(FadeIn(card_iso[0], card_iso[1]), run_time=0.5)
        self._at(119.7, "P3_iso_arrows")
        self._do(FadeIn(card_iso[3], card_iso[4], card_iso[2]), run_time=0.6)
        self._pause(0.8)

        self._at(121.6, "P3_cards_out")
        self._do(FadeOut(card_open, card_closed, card_iso), run_time=0.8)

        # --- 3B: Five Thermodynamic Processes on P-V Axes ---
        axes = Axes(
            x_range=[0, 7, 1],
            y_range=[0, 5, 1],
            x_length=6.0,
            y_length=4.0,
            axis_config={"include_tip": True},
        ).move_to(2.6 * LEFT + 0.7 * DOWN)
        labels = axes.get_axis_labels(x_label="V", y_label="P")

        v0, p0 = 2.0, 2.0
        dot_origin = Dot(axes.c2p(v0, p0), color=WHITE)
        # 02:02.7: "There are also five basic thermodynamic processes we can show on a P-V diagram."
        self._at(122.7, "P3_pv_axes")
        self._do(Write(axes), Write(labels), FadeIn(dot_origin), run_time=1.8)

        # Exact start timestamp for each of the 5 spoken processes!
        proc_specs = [
            (128.1, "Adiabatic", r"Q = 0", ORANGE, axes.plot(lambda v: p0 * (v0 / v) ** 1.30, x_range=[1.15, 5.8], color=ORANGE)),
            (135.3, "Isentropic", r"Q = 0,\; \Delta s = 0", YELLOW, axes.plot(lambda v: p0 * (v0 / v) ** 1.45, x_range=[1.25, 5.8], color=YELLOW)),
            (142.8, "Isothermal", r"T = \text{const}\;(PV = nRT)", BLUE_B, axes.plot(lambda v: (p0 * v0) / v, x_range=[0.95, 5.8], color=BLUE_B)),
            (146.8, "Isobaric", r"P = \text{const}", GREEN_B, axes.plot(lambda v: p0, x_range=[v0, 5.8], color=GREEN_B)),
            (154.5, "Isometric", r"V = \text{const}", RED, Line(axes.c2p(v0, p0), axes.c2p(v0, 4.6), color=RED)),
        ]

        proc_list = VGroup()
        curves = VGroup()
        mover = Dot(color=RED)

        for i, (t_start, name, eq, col, curve) in enumerate(proc_specs):
            t_name = Tex(name).scale(0.8).set_color(col)
            t_eq = MathTex(eq).scale(0.65)
            item = VGroup(t_name, t_eq).arrange(RIGHT, buff=0.35)
            item.move_to(np.array([1.2, 1.15 - i * 0.85, 0]), aligned_edge=LEFT)
            proc_list.add(item)
            curves.add(curve)

            self._at(t_start, f"P3_proc_{name}")
            mover.set_color(col).move_to(curve.get_start())
            self._do(Create(curve), FadeIn(item), MoveAlongPath(mover, curve), run_time=1.1, rate_func=linear)
            self.remove(mover)
            self._pause(2.5)

        self._at(160.8, "P3_out")
        self._do(FadeOut(axes, labels, dot_origin, curves, proc_list), run_time=0.8)
        self._pause(0.4)

    # =======================================================================
    # PART 4: Serving the 4-Stroke Math Step-by-Step from the Green Notes
    # (Exact Ch. 1 TransformFromCopy + YELLOW cancel + parameter substitution!)
    # =======================================================================
    def play_four_stroke_math(self):
        self._set_pace("Part4")
        self._ensure_notes(3)

        # 02:41.9: "Alright, now let's write the equations for four strokes."
        self._at(161.9, "P4_title")
        self._play_section_title(Tex(r"4\text{-}Stroke\, Equations", font_size=85), hold=1.2)

        # ---- 1. COMPRESSION & EXPANSION (Closed, Isentropic) ----
        # 02:45.2: "For compression and expansion, both valves are closed and we assume an isentropic process."
        strokeHdr = VGroup(
            Tex("Compression / Expansion").scale(1.0),
            Tex("(Closed, Isentropic)").scale(0.7).set_color(YELLOW),
        ).arrange(DOWN, buff=0.15).move_to(1.7 * UP)
        self._at(165.2, "P4_comp_hdr")
        self._do(FadeIn(strokeHdr), run_time=0.8)

        # Copy First Law from green note box2
        fl_copy = MathTex(r"\Delta U", "=", "Q", "-", "W").scale(1.25).move_to(0.2 * UP)
        self._at(168.0, "P4_comp_fl")
        self._do(Circumscribe(self.note_first_law, buff=0), run_time=0.7)
        self._do(TransformFromCopy(self.note_first_law[0], fl_copy), run_time=0.8)
        self._pause(0.6)

        # 02:51.2: "Since no heat enters or leaves,"
        qZero = MathTex("Q = 0").set_color(YELLOW).next_to(fl_copy, DOWN, buff=0.4)
        self._at(171.2, "P4_comp_q0")
        self._do(fl_copy[2].animate.set_color(YELLOW), FadeIn(qZero), run_time=0.7)
        self._pause(0.7)

        # 02:53.4: "the change in internal energy is just minus the work."
        fl_iso = MathTex(r"\Delta U", "=", "-", "W").scale(1.25).move_to(0.2 * UP)
        self._at(173.4, "P4_comp_minusW")
        self._do(TransformMatchingTex(fl_copy, fl_iso), FadeOut(qZero, shift=UP), run_time=0.9)
        self._pause(0.8)

        # 02:57.0: "Using the relative volume value from the air table, the ratio..."
        vrRatio = MathTex(r"\frac{v_{r2}}{v_{r1}}", "=", r"\frac{V_2}{V_1}").scale(1.25).move_to(0.2 * UP)
        self._at(179.5, "P4_comp_ratio")
        self._do(FadeTransform(fl_iso, vrRatio), run_time=1.0)
        self._pause(0.8)

        # 03:06.2: "So we just scale the relative volume by the volume ratio."
        vrSolved = MathTex(r"v_{r2}", "=", r"v_{r1}", r"\cdot \frac{V_2}{V_1}").scale(1.25).move_to(0.2 * UP)
        self._at(186.2, "P4_comp_solved")
        self._do(TransformMatchingShapes(vrRatio, vrSolved), run_time=0.9)
        self._pause(0.8)

        # 03:10.0: "From there we find the new temperature,"
        stepT2 = MathTex(r"T_2 = V_r\_T(v_{r2})").scale(0.95).next_to(vrSolved, DOWN, buff=0.55)
        stepP2 = MathTex(r"P_2 = \rho_2 \cdot R \cdot T_2").scale(0.95).next_to(stepT2, DOWN, buff=0.35)
        self._at(190.0, "P4_comp_T2")
        self._do(Write(stepT2), run_time=0.9)
        self._pause(0.5)

        # 03:12.2: "and then the new pressure comes right from the ideal gas law."
        self._at(192.2, "P4_comp_P2")
        self._do(Circumscribe(self.note_ideal_gas, buff=0), Write(stepP2), run_time=1.0)
        self._pause(0.8)

        # 03:14.8: Pin v_r2 equation into green box4
        note_iso = self._build_note_isentropic()
        self._at(194.8, "P4_comp_pin")
        self._do(FadeOut(stepT2, stepP2), ReplacementTransform(vrSolved, note_iso[0]), run_time=0.6)
        self._do(Create(note_iso[1]), run_time=0.5)
        self.note_isentropic = note_iso
        self._pause(0.6)

        # ---- 2. COMBUSTION (Closed, Isometric) ----
        # 03:16.4: "For combustion, we treat it as an isometric process."
        combHdr = VGroup(
            Tex("Combustion").scale(1.0),
            Tex("(Closed, Isometric)").scale(0.7).set_color(YELLOW),
        ).arrange(DOWN, buff=0.15).move_to(1.7 * UP)
        self._at(196.4, "P4_comb_hdr")
        self._do(ReplacementTransform(strokeHdr, combHdr), run_time=0.8)

        fl_copy2 = MathTex(r"\Delta U", "=", "Q", "-", "W").scale(1.25).move_to(0.2 * UP)
        self._at(197.8, "P4_comb_fl")
        self._do(Circumscribe(self.note_first_law, buff=0), run_time=0.6)
        self._do(TransformFromCopy(self.note_first_law[0], fl_copy2), run_time=0.7)
        self._pause(0.5)

        # 03:20.2: "The piston hasn't moved yet, so work is zero."
        wZero = MathTex(r"W = 0\;(\Delta V = 0)").set_color(YELLOW).next_to(fl_copy2, DOWN, buff=0.4)
        self._at(200.2, "P4_comb_w0")
        self._do(fl_copy2[4].animate.set_color(YELLOW), FadeIn(wZero), run_time=0.7)
        self._pause(0.7)

        fl_comb = MathTex(r"\Delta U", "=", r"Q_{\mathrm{in}}").scale(1.25).move_to(0.2 * UP)
        self._at(202.0, "P4_comb_qin")
        self._do(TransformMatchingTex(fl_copy2, fl_comb), FadeOut(wZero, shift=UP), run_time=0.8)
        self._pause(0.6)

        # 03:23.7: "That means the new internal energy is just the current internal energy plus added heat / mass."
        uExpand = MathTex(r"m \cdot (u_3 - u_2) = Q_{\mathrm{in}}").scale(1.2).move_to(0.2 * UP)
        self._at(203.7, "P4_comb_expand")
        self._do(TransformMatchingShapes(fl_comb, uExpand), run_time=0.8)
        self._pause(0.6)

        uSolved = MathTex(r"u_3", "=", r"u_2", "+", r"\frac{Q_{\mathrm{in}}}{m}").scale(1.25).move_to(0.2 * UP)
        self._at(205.5, "P4_comb_u3")
        self._do(TransformMatchingShapes(uExpand, uSolved), run_time=0.9)
        self._pause(0.8)

        # 03:30.5: "To find the added heat, we multiply the fuel mass, gasoline's energy, and fuel efficiency."
        qEq1 = MathTex(r"Q_{\mathrm{in}} =", r"m_{\mathrm{fuel}}", r"\cdot", r"\mathrm{LHV}", r"\cdot", r"\eta").scale(0.95).next_to(uSolved, DOWN, buff=0.6)
        self._at(210.5, "P4_comb_qeq1")
        self._do(Write(qEq1), run_time=1.2)
        self._pause(0.5)

        # 03:36.5: "Fuel mass is air mass divided by the air-fuel ratio, which is around 14."
        self._at(216.5, "P4_comb_sub1")
        sub1 = MathTex(r"m_{\mathrm{fuel}} = \frac{m}{14.3}").scale(0.8).set_color(YELLOW).next_to(qEq1, DOWN, buff=0.35)
        self._do(qEq1[1].animate.set_color(YELLOW), FadeIn(sub1), run_time=0.7)
        self._pause(0.6)

        qEq2 = MathTex(r"Q_{\mathrm{in}} =", r"\frac{m}{14.3}", r"\cdot", r"\mathrm{LHV}", r"\cdot", r"\eta").scale(0.95).next_to(uSolved, DOWN, buff=0.6)
        self._at(220.5, "P4_comb_qeq2")
        self._do(TransformMatchingTex(qEq1, qEq2), FadeOut(sub1, shift=UP), run_time=0.8)

        # 03:42.5: "Gasoline's energy is about 46,000 kilojoules per kilogram,"
        self._at(222.5, "P4_comb_sub2")
        sub2 = MathTex(r"\mathrm{LHV}_{\mathrm{gasoline}} = 46400\;\mathrm{kJ/kg}").scale(0.8).set_color(YELLOW).next_to(qEq2, DOWN, buff=0.35)
        self._do(qEq2[3].animate.set_color(YELLOW), FadeIn(sub2), run_time=0.7)
        self._pause(0.6)

        qEq3 = MathTex(r"Q_{\mathrm{in}} =", r"\frac{m}{14.3}", r"\cdot", r"46400", r"\cdot", r"\eta").scale(0.95).next_to(uSolved, DOWN, buff=0.6)
        self._at(225.2, "P4_comb_qeq3")
        self._do(TransformMatchingTex(qEq2, qEq3), FadeOut(sub2, shift=UP), run_time=0.8)

        # 03:46.6: "and we use a rough efficiency of 30%."
        self._at(226.6, "P4_comb_sub3")
        sub3 = MathTex(r"\eta = 0.30").scale(0.8).set_color(YELLOW).next_to(qEq3, DOWN, buff=0.35)
        self._do(qEq3[5].animate.set_color(YELLOW), FadeIn(sub3), run_time=0.6)
        self._pause(0.6)

        qEq4 = MathTex(r"Q_{\mathrm{in}} =", r"\frac{m}{14.3}", r"\cdot", r"46400", r"\cdot", r"0.3").scale(0.95).next_to(uSolved, DOWN, buff=0.6)
        self._at(228.8, "P4_comb_qeq4")
        self._do(TransformMatchingTex(qEq3, qEq4), FadeOut(sub3, shift=UP), run_time=0.8)
        self._pause(0.6)

        # 03:50.3: "From the new internal energy we get the peak temperature, and pressure jumps proportionally."
        combTP = MathTex(r"T_3 = u\_T(u_3)", r"\quad\Rightarrow\quad", r"P_3 = P_2 \cdot \frac{T_3}{T_2}").scale(0.9).next_to(qEq4, DOWN, buff=0.4)
        self._at(230.3, "P4_comb_TP")
        self._do(Circumscribe(self.note_ideal_gas, buff=0), Write(combTP), run_time=1.4)
        self._pause(0.9)

        # 03:56.0: Pin u3 equation into green box5
        note_comb = self._build_note_combustion()
        self._at(236.0, "P4_comb_pin")
        self._do(FadeOut(qEq4, combTP), ReplacementTransform(uSolved, note_comb[0]), run_time=0.6)
        self._do(Create(note_comb[1]), run_time=0.5)
        self.note_combustion = note_comb
        self._pause(0.6)

        # ---- 3. INTAKE & EXHAUST (Open, Isobaric) ----
        # 03:57.7: "Finally, for intake and exhaust, it's an open, isobaric system."
        ieHdr = VGroup(
            Tex("Intake / Exhaust").scale(1.0),
            Tex("(Open, Isobaric)").scale(0.7).set_color(YELLOW),
        ).arrange(DOWN, buff=0.15).move_to(1.7 * UP)
        self._at(237.7, "P4_ie_hdr")
        self._do(ReplacementTransform(combHdr, ieHdr), run_time=0.8)

        inTitle = Tex("Intake:").scale(0.85).set_color(BLUE_B)
        inEq = MathTex(r"m_{\mathrm{in}} = \rho_{\mathrm{atm}} \cdot \Delta V,\quad T_{\mathrm{new}} = \frac{U + U_{\mathrm{in}}}{m_{\mathrm{new}} \cdot c_p}").scale(0.82)
        inRow = VGroup(inTitle, inEq).arrange(RIGHT, buff=0.35).move_to(0.25 * UP)

        exTitle = Tex("Exhaust:").scale(0.85).set_color(RED_B)
        exEq = MathTex(r"P = P_{\mathrm{atm}} = 101325\;\mathrm{Pa},\quad m = \frac{P \cdot V}{R \cdot T}").scale(0.82)
        exRow = VGroup(exTitle, exEq).arrange(RIGHT, buff=0.35).next_to(inRow, DOWN, buff=0.7)

        # 04:01.7: "During intake, fresh air comes in and mixes..."
        self._at(241.7, "P4_intake")
        self._do(Write(inRow), run_time=1.3)
        self._pause(0.8)

        # 04:07.7: "During exhaust, the pressure drops to atmospheric..."
        self._at(247.7, "P4_exhaust")
        self._do(Write(exRow), run_time=1.3)
        self._pause(1.0)

        self._at(254.8, "P4_out")
        self._do(FadeOut(ieHdr, inRow, exRow), run_time=0.8)
        self._pause(0.4)

    # =======================================================================
    # PART 4B: Why Instant Energy Addition? (Real-Time vs Detailed Spark)
    # =======================================================================
    def play_realtime_combustion_assumption(self):
        self._set_pace("Part4b")
        self._ensure_notes(5)

        # 04:16.1: "Now, the good thing is it works — the bad thing is, real combustion is not like this."
        self._at(256.1, "P4b_title")
        self._play_section_title(Tex(r"Real\text{-}Time\, Approximation", font_size=85), hold=1.5)

        # Two minimalist comparison boxes: Detailed Reality vs Real-Time Model
        real_box = Rectangle(width=5.2, height=2.6).set_stroke(color=WHITE, width=2).move_to(3.4 * LEFT + 0.45 * UP)
        real_title = Tex("Detailed Spark Reality").scale(0.85).set_color(RED_B).next_to(real_box.get_top(), DOWN, buff=0.25)
        real_items = VGroup(
            Tex(r"$\bullet$ 3D CFD + Flame Front"),
            Tex(r"$\bullet$ Chemical Kinetics"),
            Tex(r"$\bullet$ Non-Ideal, Fast Process"),
        ).scale(0.62).arrange(DOWN, aligned_edge=LEFT, buff=0.18).next_to(real_title, DOWN, buff=0.25)
        real_cost = Tex("Too Slow for 10,000 Hz").scale(0.68).set_color(RED).next_to(real_box, DOWN, buff=0.25)
        real_grp = VGroup(real_box, real_title, real_items, real_cost)

        sim_box = Rectangle(width=5.2, height=2.6).set_stroke(color=WHITE, width=2).move_to(3.4 * RIGHT + 0.45 * UP)
        sim_title = Tex("Our Real-Time Model").scale(0.85).set_color(YELLOW).next_to(sim_box.get_top(), DOWN, buff=0.25)
        sim_items = VGroup(
            Tex(r"$\bullet$ Ideal Gas + Exp. Fuel Energy"),
            Tex(r"$\bullet$ Add $Q_{\mathrm{in}}$ to Current State"),
            Tex(r"$\bullet$ Scientific \& 0.1 ms / step"),
        ).scale(0.62).arrange(DOWN, aligned_edge=LEFT, buff=0.18).next_to(sim_title, DOWN, buff=0.25)
        sim_cost = Tex("Runs Real-Time @ 10 kHz").scale(0.68).set_color(GREEN).next_to(sim_box, DOWN, buff=0.25)
        sim_grp = VGroup(sim_box, sim_title, sim_items, sim_cost)

        # 04:21.1: "To model the whole spark process accurately, you need complex fluid simulations..."
        self._at(261.1, "P4b_real_box")
        self._do(Create(real_box), FadeIn(real_title), run_time=0.7)
        self._at(263.7, "P4b_real_item1")
        self._do(FadeIn(real_items[0]), run_time=0.5)
        self._at(266.2, "P4b_real_item2")
        self._do(FadeIn(real_items[1]), run_time=0.5)
        self._at(268.2, "P4b_real_item3")
        self._do(FadeIn(real_items[2]), run_time=0.5)
        # 04:31.5: "We definitely cannot run at 10,000 Hertz."
        self._at(271.5, "P4b_real_cost")
        self._do(FadeIn(real_cost), run_time=0.6)
        self._pause(1.0)

        # 04:34.5: "So instead, just to give a rough idea and keep it at least a bit scientific..."
        self._at(274.5, "P4b_sim_box")
        self._do(Create(sim_box), FadeIn(sim_title, sim_items, sim_cost), run_time=1.0)
        self._pause(1.5)

        self._at(278.8, "P4b_boxes_out")
        self._do(FadeOut(real_grp, sim_grp), run_time=0.7)

        # Clean P vs theta plot for Our Real-Time Combustion Model (+Q_in at TDC)
        ax_p = Axes(
            x_range=[300, 440, 30],
            y_range=[0, 55, 10],
            x_length=7.2,
            y_length=3.6,
            axis_config={"include_tip": True},
        ).move_to(0.55 * DOWN)
        x_l = MathTex(r"\theta\;(^\circ)").scale(0.7).next_to(ax_p.x_axis, DOWN, buff=0.18)
        y_l = MathTex(r"P\;(bar)").scale(0.7).next_to(ax_p.y_axis, LEFT, buff=0.15).shift(UP)

        def p_instant(deg):
            if deg < 360.0:
                return 18.0 * math.exp(-((deg - 360.0) / 36.0) ** 2)
            return 48.0 * math.exp(-((deg - 360.0) / 34.0) ** 2)

        curve_inst_left = ax_p.plot(p_instant, x_range=[310, 359.8], color=YELLOW, stroke_width=4)
        curve_inst_jump = Line(ax_p.c2p(360, 18.0), ax_p.c2p(360, 48.0), color=RED, stroke_width=4)
        curve_inst_right = ax_p.plot(p_instant, x_range=[360.2, 430], color=YELLOW, stroke_width=4)

        lbl_inst_b = Tex(r"Our Model ($+Q_{\mathrm{in}}$ at TDC)").scale(0.65).set_color(YELLOW).next_to(curve_inst_jump, UP, buff=0.18)

        # 04:39.7: "...use ideal gas experimental data and just add the fuel energy directly at TDC."
        self._at(279.7, "P4b_plot_in")
        self._do(FadeIn(ax_p, x_l, y_l), run_time=0.7)
        self._do(Create(curve_inst_left), run_time=1.4)
        # 04:42.2: "...add the fuel energy directly to the current state at top dead center."
        self._at(282.2, "P4b_plot_jump")
        self._do(Create(curve_inst_jump), FadeIn(lbl_inst_b), run_time=0.9)
        self._do(Create(curve_inst_right), run_time=1.6)
        self._pause(1.5)

        self._at(289.2, "P4b_out")
        self._do(FadeOut(
            ax_p, x_l, y_l, curve_inst_left, curve_inst_jump, curve_inst_right, lbl_inst_b,
        ), run_time=0.8)
        self._pause(0.4)

    # =======================================================================
    # PART 5: Table A-17 -> Polynomial / Power-Law Curve Fitting
    # =======================================================================
    def play_table_a17(self):
        self._set_pace("Part5")
        self._ensure_notes(5)

        # 04:50.4: "Now let's look at Table A-17."
        self._at(290.4, "P5_title")
        self._play_section_title(Tex(r"Table\, A\text{-}17", font_size=95), hold=1.2)

        # Stylized Table A-17 on left, numerical lookup + interpolation example on right
        table_data = [
            ["300", "214.07", "621.2"],
            ["500", "359.49", "170.6"],
            ["1000", "758.94", "25.17"],
            ["1500", "1205.41", "7.152"],
            ["2000", "1678.70", "2.776"],
        ]
        tbl = Table(
            table_data,
            col_labels=[MathTex(r"T\,(K)"), MathTex(r"u\,(kJ/kg)"), MathTex(r"v_r")],
            include_outer_lines=True,
            line_config={"stroke_width": 1.2, "color": WHITE},
            element_to_mobject_config={"font_size": 24},
        ).scale(0.56).move_to(3.2 * LEFT + 0.45 * DOWN)

        # 04:53.7: "It lists air properties like internal energy and relative volume for different temperatures."
        self._at(293.7, "P5_tbl_create")
        self._do(Create(tbl), run_time=1.8)
        self._pause(0.5)

        # 1) Simple direct lookup example: T = 500 K
        ex_hdr1 = Tex("Example 1: Direct Lookup").scale(0.75).set_color(YELLOW).move_to(3.15 * RIGHT + 1.05 * UP)
        row_500_hl = SurroundingRectangle(
            VGroup(tbl.get_cell((3, 1)), tbl.get_cell((3, 3))),
            color=YELLOW, buff=0, stroke_width=3,
        )
        ex_t500 = MathTex(r"T = 500\,\mathrm{K}").scale(0.78).next_to(ex_hdr1, DOWN, buff=0.35)
        ex_res500 = MathTex(r"\Rightarrow\; u = 359.49\;\mathrm{kJ/kg},\quad v_r = 170.6").scale(0.68).next_to(ex_t500, DOWN, buff=0.28)

        # 04:58.5: "For example, at 500 Kelvin, we just read across the row:"
        self._at(298.5, "P5_ex1_500K")
        self._do(FadeIn(ex_hdr1), Create(row_500_hl), Write(ex_t500), run_time=1.2)
        self._pause(0.5)

        # 05:02.5: "internal energy is about 360, and relative volume is about 170."
        self._at(302.5, "P5_ex1_res")
        self._do(Write(ex_res500), run_time=1.2)
        self._pause(1.3)

        # 2) Interpolation example: T = 400 K (between 300 K [row 2] and 500 K [row 3])
        ex_hdr2 = Tex("Example 2: Interpolation").scale(0.75).set_color(YELLOW).move_to(3.15 * RIGHT + 1.05 * UP)
        row_300_500_hl = SurroundingRectangle(
            VGroup(tbl.get_cell((2, 1)), tbl.get_cell((3, 3))),
            color=YELLOW, buff=0, stroke_width=3,
        )
        ex_t400 = MathTex(r"T = 400\,\mathrm{K}\;\;(300 < 400 < 500)").scale(0.68).next_to(ex_hdr2, DOWN, buff=0.32)
        ex_interp = MathTex(
            r"u(400) = 214.07 + \frac{400-300}{500-300}(359.49 - 214.07)"
        ).scale(0.54).next_to(ex_t400, DOWN, buff=0.28)
        ex_interp_val = MathTex(r"= 286.78\;\mathrm{kJ/kg}").scale(0.72).set_color(YELLOW).next_to(ex_interp, DOWN, buff=0.25)

        # 05:08.5: "But if we want a value in between, like 400 Kelvin,"
        self._at(308.5, "P5_ex2_400K")
        self._do(
            ReplacementTransform(ex_hdr1, ex_hdr2),
            ReplacementTransform(row_500_hl, row_300_500_hl),
            ReplacementTransform(ex_t500, ex_t400),
            FadeOut(ex_res500),
            run_time=1.1,
        )
        self._pause(0.5)

        # 05:12.2: "we have to interpolate between the 300 and 500 rows,"
        self._at(312.2, "P5_ex2_interp")
        self._do(Write(ex_interp), run_time=1.4)
        self._pause(0.5)

        # 05:16.4: "which gives about 287 kilojoules per kilogram."
        self._at(316.4, "P5_ex2_val")
        self._do(Write(ex_interp_val), run_time=0.9)
        self._pause(1.3)

        self._at(319.2, "P5_tbl_out")
        self._do(FadeOut(tbl, row_300_500_hl, ex_hdr2, ex_t400, ex_interp, ex_interp_val), run_time=0.8)

        # Plot Table A-17 points + fitted curves (exact Ch. 3 MAROON curve aesthetic)
        a17_T = [300, 500, 700, 1000, 1300, 1600, 2000]
        a17_u = [214.07, 359.49, 512.33, 758.94, 1022.82, 1298.30, 1678.70]
        a17_vr = [621.2, 170.6, 67.80, 25.17, 11.43, 5.804, 2.776]

        ax_u = Axes(
            x_range=[300, 2100, 600],
            y_range=[0, 2000, 500],
            x_length=5.0,
            y_length=2.8,
            axis_config={"include_tip": False},
        ).move_to(3.4 * LEFT + 0.55 * DOWN)
        dots_u = VGroup(*[Dot(ax_u.c2p(t, u), color=WHITE, radius=0.06) for t, u in zip(a17_T, a17_u)])
        curve_u = ax_u.plot(lambda t: a17_T_to_u(t), x_range=[300, 2050], color=MAROON, stroke_width=4)
        eq_u = MathTex(r"u(T) = \left(\frac{250 T + 18260}{1073}\right)^{1.2015}").scale(0.58).next_to(ax_u, UP, buff=0.22)
        eq_u_inv = MathTex(r"T(u) = 4.292\, u^{0.8323} - 73.04").scale(0.60).set_color(YELLOW).next_to(ax_u, DOWN, buff=0.22)
        bi_u = MathTex(r"T \rightleftarrows u").scale(0.75).set_color(YELLOW).move_to(ax_u.c2p(1200, 1650))

        ax_vr = Axes(
            x_range=[300, 2100, 600],
            y_range=[0, 700, 200],
            x_length=5.0,
            y_length=2.8,
            axis_config={"include_tip": False},
        ).move_to(3.4 * RIGHT + 0.55 * DOWN)
        dots_vr = VGroup(*[Dot(ax_vr.c2p(t, vr), color=WHITE, radius=0.06) for t, vr in zip(a17_T, a17_vr)])
        curve_vr = ax_vr.plot(lambda t: a17_T_to_Vr(t), x_range=[300, 2050], color=MAROON, stroke_width=4)
        eq_vr = MathTex(r"v_r(T)\;=\;\text{Piecewise Power Fit}").scale(0.62).next_to(ax_vr, UP, buff=0.32)
        eq_vr_inv = MathTex(r"T(v_r)\;=\;\text{Exact Inverse Fit}").scale(0.62).set_color(YELLOW).next_to(ax_vr, DOWN, buff=0.22)
        bi_vr = MathTex(r"T \rightleftarrows v_r").scale(0.75).set_color(YELLOW).move_to(ax_vr.c2p(1350, 520))

        # 05:20.3: "To avoid reading a table and interpolating at every single step,"
        self._at(320.3, "P5_fits_axes")
        self._do(FadeIn(ax_u, ax_vr, dots_u, dots_vr), run_time=1.0)
        self._pause(0.4)

        # 05:23.7: "I curve-fitted Table A-17 into mathematical functions,"
        self._at(323.7, "P5_fits_curves")
        self._do(Create(curve_u), Write(eq_u), Create(curve_vr), Write(eq_vr), run_time=1.6)
        self._pause(0.5)

        # 05:27.0: "and more importantly, made them reversible."
        self._at(327.0, "P5_fits_inv")
        self._do(Write(eq_u_inv), Write(eq_vr_inv), FadeIn(bi_u, bi_vr), run_time=1.1)

        # Animate bidirectional exact lookup synced to T->u->T (330.5-333.2) & T->vr->T (333.8-336.8)
        t_demo_u = 1500.0
        u_demo = a17_T_to_u(t_demo_u)
        pt_u_x = ax_u.c2p(t_demo_u, 0)
        pt_u_curve = ax_u.c2p(t_demo_u, u_demo)
        pt_u_y = ax_u.c2p(300, u_demo)
        arr_u_fwd = VGroup(
            DashedLine(pt_u_x, pt_u_curve, color=YELLOW),
            DashedLine(pt_u_curve, pt_u_y, color=YELLOW),
        )
        dot_u_demo = Dot(pt_u_curve, color=YELLOW, radius=0.08)

        t_demo_vr = 600.0
        vr_demo = a17_T_to_Vr(t_demo_vr)
        pt_vr_x = ax_vr.c2p(t_demo_vr, 0)
        pt_vr_curve = ax_vr.c2p(t_demo_vr, vr_demo)
        pt_vr_y = ax_vr.c2p(300, vr_demo)
        arr_vr_fwd = VGroup(
            DashedLine(pt_vr_x, pt_vr_curve, color=YELLOW),
            DashedLine(pt_vr_curve, pt_vr_y, color=YELLOW),
        )
        dot_vr_demo = Dot(pt_vr_curve, color=YELLOW, radius=0.08)

        rev_u = VGroup(
            Line(pt_u_y, pt_u_curve, color=GREEN, stroke_width=3.5),
            Line(pt_u_curve, pt_u_x, color=GREEN, stroke_width=3.5),
        )
        rev_vr = VGroup(
            Line(pt_vr_y, pt_vr_curve, color=GREEN, stroke_width=3.5),
            Line(pt_vr_curve, pt_vr_x, color=GREEN, stroke_width=3.5),
        )

        # 05:30.2: "...go directly from temperature to internal energy..."
        self._at(330.2, "P5_u_fwd")
        self._do(Create(arr_u_fwd), FadeIn(dot_u_demo), run_time=0.9)
        # 05:32.3: "...and back,"
        self._at(332.3, "P5_u_rev")
        self._do(Create(rev_u), Circumscribe(self.note_combustion, buff=0), run_time=0.8)

        # 05:33.8: "...or from temperature to relative volume..."
        self._at(333.8, "P5_vr_fwd")
        self._do(Create(arr_vr_fwd), FadeIn(dot_vr_demo), run_time=0.9)
        # 05:35.6: "...and back, with no interpolation needed."
        self._at(335.6, "P5_vr_rev")
        self._do(Create(rev_vr), Circumscribe(self.note_isentropic, buff=0), run_time=0.8)
        self._pause(0.8)

        self._at(337.7, "P5_fits_out")
        self._do(FadeOut(
            ax_u, ax_vr, dots_u, dots_vr, curve_u, curve_vr,
            eq_u, eq_vr, eq_u_inv, eq_vr_inv, bi_u, bi_vr,
            arr_u_fwd, dot_u_demo, arr_vr_fwd, dot_vr_demo, rev_u, rev_vr,
        ), run_time=0.8)
        self._pause(0.4)

        # Numerical Compression Example (CR = 8) with synchronized piston-cylinder animation on the left
        comp_hdr = Tex(r"Compression Example ($CR = 8$)").scale(0.85).set_color(YELLOW).move_to(1.85 * UP)

        ex_cx = -3.9
        p_svg = SVGMobject(file_name="piston.svg").scale(0.42)
        p_w = p_svg.width
        p_h = p_svg.height
        ex_half = p_w / 2.0 + 0.06
        y_head_ex = 1.05
        h_max_gas = 2.40
        h_min_gas = h_max_gas / 8.0
        y_cyl_bot_ex = y_head_ex - h_max_gas - p_h - 0.15

        ex_lwall = Line(np.array([ex_cx - ex_half, y_cyl_bot_ex, 0]), np.array([ex_cx - ex_half, y_head_ex, 0])).set_stroke(color=WHITE, width=3)
        ex_rwall = Line(np.array([ex_cx + ex_half, y_cyl_bot_ex, 0]), np.array([ex_cx + ex_half, y_head_ex, 0])).set_stroke(color=WHITE, width=3)
        ex_head = Line(np.array([ex_cx - ex_half - 0.12, y_head_ex, 0]), np.array([ex_cx + ex_half + 0.12, y_head_ex, 0])).set_stroke(color=WHITE, width=4)

        def closed_valve(xv):
            return VGroup(
                Line(np.array([xv, y_head_ex + 0.45, 0]), np.array([xv, y_head_ex - 0.02, 0])).set_stroke(width=5, color=YELLOW),
                Line(np.array([xv - 0.18, y_head_ex - 0.02, 0]), np.array([xv + 0.18, y_head_ex - 0.02, 0])).set_stroke(width=5, color=YELLOW),
            )
        ex_valves = VGroup(closed_valve(ex_cx - 0.38), closed_valve(ex_cx + 0.38))
        ex_static = VGroup(ex_lwall, ex_rwall, ex_head, ex_valves)

        comp_s = ValueTracker(0.0)

        def comp_state(s):
            v_ratio = 1.0 - s * (7.0 / 8.0)
            vr = VR1 * v_ratio
            T_now = a17_Vr_to_T(vr)
            P_now = (P1 / 1e5) * (T_now / T1) / v_ratio
            gas_h = h_max_gas * v_ratio
            return v_ratio, T_now, P_now, gas_h

        ex_gas = always_redraw(lambda: Rectangle(
            width=2.0 * ex_half - 0.06,
            height=comp_state(comp_s.get_value())[3],
            fill_color=temp_to_hex(comp_state(comp_s.get_value())[1]),
            fill_opacity=0.62,
            stroke_width=0,
        ).move_to(np.array([ex_cx, y_head_ex - comp_state(comp_s.get_value())[3] / 2.0, 0])))

        ex_piston = always_redraw(lambda: p_svg.copy().move_to(
            np.array([ex_cx, y_head_ex - comp_state(comp_s.get_value())[3] - p_h / 2.0 + 0.04, 0])
        ))

        ex_v_brace = always_redraw(lambda: BraceBetweenPoints(
            np.array([ex_cx - ex_half - 0.12, y_head_ex - comp_state(comp_s.get_value())[3], 0]),
            np.array([ex_cx - ex_half - 0.12, y_head_ex, 0]),
            direction=LEFT,
            buff=0.05,
        ))
        ex_v_lbl = always_redraw(lambda: Text(
            "V₁" if comp_s.get_value() < 0.5 else "V₂ = V₁/8",
            font_size=20,
            color=YELLOW,
        ).next_to(ex_v_brace, LEFT, buff=0.1))

        ex_readout = always_redraw(lambda: Text(
            f"T = {comp_state(comp_s.get_value())[1]:5.1f} K   P = {comp_state(comp_s.get_value())[2]:4.1f} bar",
            font="Monospace",
            font_size=18,
            color=WHITE,
        ).move_to(np.array([ex_cx, y_cyl_bot_ex - 0.42, 0])))

        # 05:38.8: "Let's see how it works with a quick example using a compression ratio of 8."
        self._at(338.8, "P5_comp_in")
        self._do(FadeIn(comp_hdr, ex_gas, ex_piston, ex_static, ex_v_brace, ex_v_lbl, ex_readout), run_time=1.1)
        self._pause(0.5)

        # 05:45.0: "the temperature is 300 Kelvin, so our function gives a relative volume of about 620."
        eq_x = 2.05 * RIGHT
        c_step1 = MathTex(r"T_1 = 300\,\mathrm{K}", r"\;\xrightarrow{\;T\_V_r\;}\;", r"v_{r1} = 623.11").scale(0.82).move_to(eq_x + 0.95 * UP)
        self._at(345.0, "P5_comp_s1")
        self._do(Write(c_step1), run_time=1.4)
        self._pause(0.7)

        # 05:51.0: "As the piston squeezes the volume down to one eighth..."
        c_step2 = MathTex(r"v_{r2}", "=", r"v_{r1}", r"\cdot", r"\frac{V_2}{V_1}").scale(0.88).move_to(eq_x + 0.20 * DOWN)
        self._at(350.5, "P5_comp_s2_copy")
        self._do(Circumscribe(self.note_isentropic, buff=0), TransformFromCopy(self.note_isentropic[0], c_step2), run_time=0.8)
        self._pause(0.4)

        c_step2_sub = MathTex(r"v_{r2}", "=", r"623.11", r"\cdot", r"\frac{1}{8}", "=", r"77.89").scale(0.86).move_to(eq_x + 0.20 * DOWN)
        c_step2_sub[6].set_color(YELLOW)
        # 05:51.8: Compress the piston 8x right while user says "squeezes the volume down to 1/8... about 78"
        self._at(351.8, "P5_comp_squeeze")
        self._do(
            comp_s.animate.set_value(1.0),
            TransformMatchingTex(c_step2, c_step2_sub),
            run_time=3.5,
            rate_func=smooth,
        )
        self._pause(0.7)

        # 06:00.5: "Feeding that into the reversible function immediately gives a new temperature of about 670 K..."
        c_step3 = MathTex(r"v_{r2} = 77.89", r"\;\xrightarrow{\;V_r\_T\;}\;", r"T_2 = 672.3\,\mathrm{K}").scale(0.82).move_to(eq_x + 1.25 * DOWN)
        c_step3[2].set_color(YELLOW)
        self._at(360.5, "P5_comp_s3")
        self._do(Write(c_step3), Indicate(ex_gas, color=ORANGE), run_time=1.4)
        self._pause(0.7)

        # 06:08.6: "And the ideal gas law gives about 18 bar."
        p_arrows = VGroup(*[
            Arrow(
                np.array([ex_cx + dx, y_head_ex - 0.03, 0]),
                np.array([ex_cx + dx, y_head_ex - h_min_gas + 0.02, 0]),
                buff=0, color=GREEN, stroke_width=3.5, tip_length=0.14,
            )
            for dx in (-0.42, 0.0, 0.42)
        ])
        c_step4 = MathTex(r"P_2 = \rho_2 \cdot R \cdot T_2 = 18.16\;\mathrm{bar}").scale(0.82).set_color(GREEN).move_to(eq_x + 2.15 * DOWN)
        self._at(368.6, "P5_comp_s4")
        self._do(Circumscribe(self.note_ideal_gas, buff=0), Write(c_step4), FadeIn(p_arrows), run_time=1.2)
        self._pause(1.8)

        self._at(371.1, "P5_out")
        self._do(FadeOut(
            comp_hdr, ex_gas, ex_piston, ex_static, ex_v_brace, ex_v_lbl, ex_readout, p_arrows,
            c_step1, c_step2_sub, c_step3, c_step4,
        ), run_time=0.8)
        self._pause(0.4)

    # =======================================================================
    # PART 6: Full 4-Stroke Cycle Animation using User's crank.svg & piston.svg
    #         + Synchronized Live Otto P-V Diagram
    # =======================================================================
    def play_four_stroke_cycle(self):
        self._set_pace("Part6")
        self._ensure_notes(5)

        # Left side: Series signature crank.svg + piston.svg + translucent rod + YELLOW valves
        cx = -3.7
        cy_crank = -2.2
        crank_scale = 0.78
        piston_scale = 0.42
        l1_vis = 0.65 * crank_scale  # ~0.507
        l2_vis = 1.32

        piston_template = SVGMobject(file_name="piston.svg").scale(piston_scale)
        piston_w = piston_template.width
        piston_h = piston_template.height
        half_cyl = piston_w / 2.0 + 0.06

        def piston_center_y(th: float) -> float:
            return cy_crank + math.sqrt(l2_vis ** 2 - (l1_vis * math.sin(th)) ** 2) + l1_vis * math.cos(th)

        y_tdc_top = cy_crank + l2_vis + l1_vis + piston_h / 2.0
        y_head = y_tdc_top + 0.28
        y_cyl_bot = cy_crank + (l2_vis - l1_vis) - piston_h / 2.0 - 0.15

        # Cylinder walls & head (clean white lines)
        left_wall = Line(np.array([cx - half_cyl, y_cyl_bot, 0]), np.array([cx - half_cyl, y_head, 0])).set_stroke(color=WHITE, width=3)
        right_wall = Line(np.array([cx + half_cyl, y_cyl_bot, 0]), np.array([cx + half_cyl, y_head, 0])).set_stroke(color=WHITE, width=3)
        head_line = Line(np.array([cx - half_cyl - 0.12, y_head, 0]), np.array([cx + half_cyl + 0.12, y_head, 0])).set_stroke(color=WHITE, width=4)
        cyl_static = VGroup(left_wall, right_wall, head_line)

        theta_vt = ValueTracker(0.0)
        ignited_flag = [False]
        combusting_flag = [False]

        # Glowing Control Volume above piston.svg
        def build_gas():
            y_top = piston_center_y(theta_vt.get_value()) + piston_h / 2.0 - 0.05
            h = max(0.05, y_head - y_top)
            T_K = cycle_state(theta_vt.get_value(), ignited_flag[0], combusting_flag[0])[2]
            return Rectangle(
                width=2.0 * half_cyl - 0.06,
                height=h,
                fill_color=temp_to_hex(T_K),
                fill_opacity=0.55,
                stroke_width=0,
            ).move_to(np.array([cx, (y_head + y_top) / 2.0, 0]))

        gas_fill = always_redraw(build_gas)

        # Preload SVGs ONCE so per-frame updates never re-parse XML from disk
        crank_base = SVGMobject(file_name="crank.svg").scale(crank_scale)
        piston_base = SVGMobject(file_name="piston.svg").scale(piston_scale)

        # User's crank.svg, thick translucent rod (Ch. 2/3 style), piston.svg
        def build_crank_piston():
            th = theta_vt.get_value()
            crank_mob = crank_base.copy().rotate(th).move_to(np.array([cx, cy_crank, 0]))
            pin = np.array([cx - l1_vis * math.sin(th), cy_crank + l1_vis * math.cos(th), 0])
            p_pos = np.array([cx, piston_center_y(th), 0])
            rod_mob = Line(pin, p_pos).set_stroke(width=34).set_opacity(0.75)
            piston_mob = piston_base.copy().move_to(p_pos)
            return VGroup(rod_mob, crank_mob, piston_mob)

        mechanism = always_redraw(build_crank_piston)

        # Chapter 3 style YELLOW valves (intake left, exhaust right)
        def build_valve(x_v, lift):
            dy = lift * 0.25
            stem = Line(np.array([x_v, y_head + 0.55 - dy, 0]), np.array([x_v, y_head - 0.02 - dy, 0])).set_stroke(width=5, color=YELLOW)
            head = Line(np.array([x_v - 0.2, y_head - 0.02 - dy, 0]), np.array([x_v + 0.2, y_head - 0.02 - dy, 0])).set_stroke(width=5, color=YELLOW)
            return VGroup(stem, head)

        intake_valve = always_redraw(lambda: build_valve(cx - 0.40, cam_lobe(theta_vt.get_value(), 0.0)))
        exhaust_valve = always_redraw(lambda: build_valve(cx + 0.40, cam_lobe(theta_vt.get_value(), math.pi / 2.0)))

        # Right side: Clean P-V Axes (matching Ch. 3 minimal style)
        pv_axes = Axes(
            x_range=[0, 820, 200],
            y_range=[0, 55, 10],
            x_length=6.4,
            y_length=3.9,
            axis_config={"include_tip": True},
        ).move_to(2.85 * RIGHT + 1.15 * DOWN)
        pv_labels = VGroup(
            MathTex("V").next_to(pv_axes.x_axis.get_right(), UR, buff=0.12),
            MathTex("P").next_to(pv_axes.y_axis.get_top(), LEFT, buff=0.18),
        )

        # Clean minimalist telemetry text above P-V diagram (Pango Text -> zero per-frame LaTeX calls!)
        def build_status():
            v_cc, p_bar, t_k, s_name, s_type = cycle_state(theta_vt.get_value(), ignited_flag[0], combusting_flag[0])
            top_line = VGroup(
                Text(s_name, font_size=28, color=YELLOW),
                Text(f"({s_type})", font_size=20, color=WHITE),
            ).arrange(RIGHT, buff=0.35)
            vals = Text(
                f"T = {t_k:4.0f} K     P = {p_bar:4.1f} bar     V = {v_cc:3.0f} cc",
                font="Monospace", font_size=19, color=WHITE,
            )
            return VGroup(top_line, vals).arrange(DOWN, buff=0.18).move_to(np.array([3.1, 1.75, 0]))

        status_txt = always_redraw(build_status)
        pv_dot = always_redraw(lambda: Dot(
            pv_axes.c2p(*cycle_state(theta_vt.get_value(), ignited_flag[0], combusting_flag[0])[:2]),
            color=YELLOW,
        ))

        # 06:12.1: "Let's put it all together and watch the four-stroke cycle."
        self._at(372.1, "P6_in")
        self._do(
            FadeIn(gas_fill, mechanism, cyl_static, intake_valve, exhaust_valve),
            Create(pv_axes), Write(pv_labels), FadeIn(status_txt, pv_dot),
            run_time=1.0,
        )
        self._pause(0.4)

        def sample_pv(th0, th1, col, ignited=True, n=65):
            pts = [pv_axes.c2p(*cycle_state(th, ignited)[:2]) for th in np.linspace(th0, th1, n)]
            vm = VMobject(color=col, stroke_width=3.5)
            vm.set_points_as_corners(pts)
            return vm

        # 1. Intake (0 -> pi) — 06:16.1: "Intake draws air in at atmospheric pressure."
        c_in = sample_pv(0.0, math.pi, BLUE_B, ignited=False)
        self._at(376.1, "P6_intake")
        self._do(theta_vt.animate.set_value(math.pi), Create(c_in), run_time=2.1, rate_func=linear)
        lbl1 = MathTex("1").scale(0.7).next_to(pv_axes.c2p(V_MAX * 1e6, P1 / 1e5), DR, buff=0.1)
        self._do(FadeIn(lbl1), run_time=0.25)

        # 2. Compression (pi -> 2*pi) — 06:18.8: "Compression squeezes it up to around 18 bar and 670 K."
        c_comp = sample_pv(math.pi + 1e-4, 2.0 * math.pi - 1e-4, YELLOW, ignited=False)
        self._at(378.8, "P6_compression")
        self._do(theta_vt.animate.set_value(2.0 * math.pi), Create(c_comp), run_time=4.2, rate_func=linear)
        lbl2 = MathTex("2").scale(0.7).next_to(pv_axes.c2p(V_CLEARANCE * 1e6, P2 / 1e5), LEFT, buff=0.12)
        self._do(FadeIn(lbl2), run_time=0.25)

        # 3. Combustion (spark at TDC) — 06:24.0: "Combustion sparks at top dead center and jumps up to ~48 bar."
        spark_pt = np.array([cx, y_head - 0.08, 0])
        spark = VGroup(*[
            Line(spark_pt, spark_pt + 0.25 * np.array([math.cos(a), math.sin(a), 0]), color=YELLOW, stroke_width=3.5)
            for a in np.linspace(-math.pi, 0, 7)
        ])
        c_comb = Line(
            pv_axes.c2p(V_CLEARANCE * 1e6, P2 / 1e5),
            pv_axes.c2p(V_CLEARANCE * 1e6, P3 / 1e5),
            color=RED, stroke_width=4,
        )
        self._at(384.0, "P6_combustion")
        ignited_flag[0] = True
        combusting_flag[0] = True
        self._do(FadeIn(spark), Create(c_comb), run_time=1.3)
        lbl3 = MathTex("3").scale(0.7).next_to(pv_axes.c2p(V_CLEARANCE * 1e6, P3 / 1e5), UL, buff=0.1)
        self._do(FadeOut(spark), FadeIn(lbl3), run_time=0.35)
        self._pause(0.4)
        combusting_flag[0] = False

        # 4. Power / Expansion (2*pi -> 3*pi) — 06:29.5: "Power expands the gas and pushes down the piston."
        c_exp = sample_pv(2.0 * math.pi + 1e-4, 3.0 * math.pi - 1e-4, MAROON, ignited=True)
        self._at(389.5, "P6_power")
        self._do(theta_vt.animate.set_value(3.0 * math.pi), Create(c_exp), run_time=3.4, rate_func=linear)
        lbl4 = MathTex("4").scale(0.7).next_to(pv_axes.c2p(V_MAX * 1e6, P4 / 1e5), UR, buff=0.1)
        self._do(FadeIn(lbl4), run_time=0.25)

        # 06:33.5: "The green shaded area is net work we get out of the cycle,"
        w_pts = list(c_comp.get_points()[::3]) + [pv_axes.c2p(V_CLEARANCE * 1e6, P3 / 1e5)] + list(c_exp.get_points()[::3])
        w_poly = Polygon(*w_pts, color=GREEN, fill_color=GREEN, fill_opacity=0.25, stroke_width=0)
        w_lbl = MathTex(r"W_{\mathrm{net}} = \oint P\,dV").scale(0.7).set_color(GREEN).move_to(pv_axes.c2p(470, 29))
        w_arr = Arrow(w_lbl.get_bottom(), pv_axes.c2p(245, 11.5), color=GREEN, buff=0.08, tip_length=0.16)
        self._at(393.5, "P6_wnet")
        self._do(FadeIn(w_poly), Write(w_lbl), GrowArrow(w_arr), run_time=1.0)

        # 5. Exhaust blowdown + sweep (3*pi -> 4*pi) — 06:36.3: "and exhaust drops back down to atmospheric pressure..."
        c_blow = Line(pv_axes.c2p(V_MAX * 1e6, P4 / 1e5), pv_axes.c2p(V_MAX * 1e6, P1 / 1e5), color=GRAY_A, stroke_width=3)
        c_exh = sample_pv(3.0 * math.pi + 1e-4, 4.0 * math.pi - 1e-4, GRAY_A, ignited=True)
        self._at(396.3, "P6_exhaust")
        self._do(Create(c_blow), run_time=0.35)
        self._do(theta_vt.animate.set_value(4.0 * math.pi), Create(c_exh), run_time=2.5, rate_func=linear)
        self._pause(0.8)

        self._at(399.8, "P6_out")
        self._do(FadeOut(
            gas_fill, mechanism, cyl_static, intake_valve, exhaust_valve,
            pv_axes, pv_labels, status_txt, pv_dot,
            c_in, c_comp, c_comb, c_exp, c_blow, c_exh,
            w_poly, w_lbl, w_arr, lbl1, lbl2, lbl3, lbl4,
        ), run_time=0.7)
        self._pause(0.4)

    # =======================================================================
    # PART 7: White-Box Summary Flowchart, C# Example & Outro
    # (Exact crankshaft.py lines 413-481 & 742-936 aesthetic!)
    # =======================================================================
    def play_summary_and_code(self):
        self._set_pace("Part7")
        self._ensure_notes(5)

        # Exact Chapter 1 white-rectangle summary flowchart
        def make_sum_block(lines):
            b = Rectangle(width=3.6, height=2.0).set_stroke(color=WHITE, width=2)
            t = Paragraph(*lines, alignment="center").scale(0.85).move_to(b.get_center())
            return VGroup(b, t)

        blk1 = make_sum_block(["Kinematics", "V(theta)"])
        blk2 = make_sum_block(["Valves &", "Spark"])
        blk3 = make_sum_block(["Table A-17", "T_new"])
        blk4 = make_sum_block(["Ideal Gas", "P_new"])
        blk5 = make_sum_block(["Force &", "Torque"])

        blocksGroup = VGroup(blk1, blk2, blk3, blk4, blk5).arrange(RIGHT, buff=1.1).scale(0.55).move_to(0.15 * UP)
        arrows = VGroup(*[
            Arrow(blocksGroup[i].get_right(), blocksGroup[i + 1].get_left(), buff=SMALL_BUFF)
            for i in range(len(blocksGroup) - 1)
        ])

        note_targets = [self.note_bb, self.note_bb, VGroup(self.note_isentropic, self.note_combustion), self.note_ideal_gas, self.note_first_law]
        # Exact spoken start for each block in the 10,000 Hz summary loop:
        # 404.0 Kinematics, 406.4 Valves & Spark, 408.6 Table A-17, 412.1 Ideal Gas, 414.6 Force & Torque
        block_starts = [404.0, 406.4, 408.6, 412.1, 414.6]
        for i in range(len(blocksGroup)):
            self._at(block_starts[i], f"P7_blk_{i}")
            self._do(FadeIn(blocksGroup[i]), Circumscribe(note_targets[i], buff=0), run_time=0.85)
            if i < len(arrows):
                self._do(GrowArrow(arrows[i]), run_time=0.25)

        # Return arrow (10,000 Hz loop) right after Force & Torque
        retY = -1.45
        retArrow = VGroup(
            Line(blocksGroup[-1].get_bottom(), np.array([blocksGroup[-1].get_x(), retY, 0])),
            Line(np.array([blocksGroup[-1].get_x(), retY, 0]), np.array([blocksGroup[0].get_x(), retY, 0])),
            Arrow(np.array([blocksGroup[0].get_x(), retY, 0]), blocksGroup[0].get_bottom(), buff=SMALL_BUFF),
        ).set_color(YELLOW)
        dtLoopLbl = MathTex(r"dt = 0.0001\,s\;(10000\,Hz)").scale(0.7).set_color(YELLOW).next_to(retArrow[1], DOWN, buff=0.2)
        self._do(Create(retArrow), FadeIn(dtLoopLbl), run_time=0.8)
        self._pause(1.0)
        self._at(417.3, "P7_loop_out")
        self._do(FadeOut(blocksGroup, arrows, retArrow, dtLoopLbl), run_time=0.6)

        # 06:58.0: "Let's put the same thing into C#."
        csExample = Text("C# Example").scale(0.85)
        self._at(418.0, "P7_cs_title")
        self._raw_play(FadeIn(csExample), run_time=0.4)
        self._raw_wait(0.9)
        self._raw_play(FadeOut(csExample), run_time=0.4)

        def build_cs_lines(raw_lines, scale_val=0.46):
            mobs = []
            indents = []
            for raw in raw_lines:
                s = raw.lstrip(" ")
                indents.append(len(raw) - len(s))
                mobs.append(Text(s, font="Monospace"))
            grp = VGroup(*mobs).arrange(DOWN, center=False, aligned_edge=LEFT).scale(scale_val)
            for mob, sp in zip(grp, indents):
                if sp > 0:
                    mob.shift(0.085 * sp * RIGHT)
            grp.move_to(0.2 * DOWN)
            return grp

        isoCode = build_cs_lines([
            "public void ChangeVolumeIsentropic(double newVolume)",
            "{",
            "    lastVolume = volume;",
            "    volume = newVolume;",
            "    double vr1 = A17.T_Vr(temperature);",
            "    double vr2 = vr1 * (volume / lastVolume);",
            "    temperature = A17.Vr_T(vr2);",
            "    density = mass / volume;",
            "    pressure = density * IdealGasProperties.R_air * temperature;",
            "}",
        ])

        # Line-by-line synced to speech (07:00.3 - 07:11.0):
        # 420.3 "In the compression function,"
        self._at(420.3, "P7_iso_hdr")
        self._do(FadeIn(isoCode[0], isoCode[1]), run_time=0.4)
        # 421.5 "we update the volume,"
        self._at(421.5, "P7_iso_vol")
        self._do(FadeIn(isoCode[2], isoCode[3]), run_time=0.5)
        # 423.0 "get the relative volume from temperature,"
        self._at(423.0, "P7_iso_vr1")
        self._do(FadeIn(isoCode[4]), Indicate(self.note_isentropic[0]), run_time=0.55)
        # 425.0 "scale it by the volume ratio,"
        self._at(425.0, "P7_iso_vr2")
        self._do(FadeIn(isoCode[5]), Indicate(self.note_isentropic[0]), run_time=0.55)
        # 427.0 "convert it back to temperature,"
        self._at(427.0, "P7_iso_T")
        self._do(FadeIn(isoCode[6]), Indicate(self.note_isentropic[0]), run_time=0.55)
        # 428.5 "and calculate pressure from the density and temperature."
        self._at(428.5, "P7_iso_P")
        self._do(FadeIn(isoCode[7], isoCode[8], isoCode[9]), Indicate(self.note_ideal_gas[0]), run_time=0.65)
        self._pause(1.2)
        self._at(431.1, "P7_iso_out")
        self._do(FadeOut(isoCode), run_time=0.5)

        ignCode = build_cs_lines([
            "public void IgniteFuelAirMixture(bool fuel)",
            "{",
            "    if (!fuel) return;",
            "    double injectedFuelMass = mass / 14.3;",
            "    double heatRelease = 46400.0 * injectedFuelMass * 0.3;",
            "    double lastTemperature = temperature;",
            "    temperature = A17.u_T(((A17.T_u(temperature) * mass) + heatRelease) / mass);",
            "    pressure = pressure * (temperature / lastTemperature);",
            "}",
        ], scale_val=0.42)

        # Line-by-line synced to speech (07:11.8 - 07:20.0):
        # 431.8 "In the ignition function,"
        self._at(431.8, "P7_ign_hdr")
        self._do(FadeIn(ignCode[0], ignCode[1], ignCode[2]), run_time=0.45)
        # 433.2 "we calculate the fuel heat,"
        self._at(433.2, "P7_ign_heat")
        self._do(FadeIn(ignCode[3], ignCode[4], ignCode[5]), run_time=0.65)
        # 435.2 "add it to internal energy, convert it right back to temperature,"
        self._at(435.2, "P7_ign_T")
        self._do(FadeIn(ignCode[6]), Indicate(self.note_combustion[0]), run_time=0.7)
        # 438.0 "and scale the pressure up."
        self._at(438.0, "P7_ign_P")
        self._do(FadeIn(ignCode[7], ignCode[8]), Indicate(self.note_ideal_gas[0]), run_time=0.6)
        self._pause(1.2)
        self._at(439.5, "P7_end_fade")
        notes = VGroup(*[n for n in (
            self.note_bb, self.note_first_law, self.note_ideal_gas, self.note_isentropic, self.note_combustion
        ) if n is not None])
        self._do(FadeOut(ignCode, notes), run_time=0.7)
        self._at(440.5, "P7_end")

    def play_outro(self):
        """Standalone Outro (14.0s) matching chapter4_speech.m4a [09:01.7 - 09:15.7] right after Unity Demo."""
        nextChapterText = Tex("Next Chapter").scale(2)
        nextChapterTopic = Tex(NEXT_CHAPTER_TOPIC)
        nextChapter = VGroup(nextChapterText, nextChapterTopic).arrange(1.5 * DOWN)
        # 09:01.9: "In the next chapter, we will dig into fluid dynamics..."
        self._raw_wait(0.2)
        self._raw_play(FadeIn(nextChapter[0]), run_time=0.8)
        self._raw_wait(0.5)
        self._raw_play(FadeIn(nextChapter[1]), run_time=0.8)
        # Hold through throttle body, intake manifold, multiple cylinders, GitHub, "see you next chapter, stay tuned"
        self._raw_wait(9.7)
        self._raw_play(FadeOut(nextChapter), run_time=1.0)
        self._raw_wait(1.0)


# ---------------------------------------------------------------------------
# Full Chapter IV Scene (00:00 - 07:20 synced to chapter4_speech.m4a)
#   manim -pqm thermodynamics.py Thermodynamics
# ---------------------------------------------------------------------------
class Thermodynamics(Chapter4Base):
    _audio_sync = True

    def construct(self):
        self.play_intro_and_blackbox()
        self.play_first_law_and_ideal_gas()
        self.play_control_volume_and_processes()
        self.play_four_stroke_math()
        self.play_realtime_combustion_assumption()
        self.play_table_a17()
        self.play_four_stroke_cycle()
        self.play_summary_and_code()
        print(f"[SYNC DONE] Total Thermodynamics duration: {self._t:.2f}s (target 440.00s)")


# ---------------------------------------------------------------------------
# Individual Part Scenes (fast per-section rendering while editing)
# ---------------------------------------------------------------------------
class Part01_IntroAndBlackBox(Chapter4Base):
    def construct(self):
        self.play_intro_and_blackbox()


class Part02_FirstLawAndIdealGas(Chapter4Base):
    def construct(self):
        self.play_first_law_and_ideal_gas()


class Part03_ControlVolumeAndProcesses(Chapter4Base):
    def construct(self):
        self.play_control_volume_and_processes()


class Part04_FourStrokeMath(Chapter4Base):
    def construct(self):
        self.play_four_stroke_math()


class Part04b_RealTimeApproximation(Chapter4Base):
    def construct(self):
        self.play_realtime_combustion_assumption()


class Part05_TableA17(Chapter4Base):
    def construct(self):
        self.play_table_a17()


class Part06_FourStrokeAnimation(Chapter4Base):
    def construct(self):
        self.play_four_stroke_cycle()


class Part07_SummaryAndCode(Chapter4Base):
    def construct(self):
        self.play_summary_and_code()


class Part08_Outro(Chapter4Base):
    def construct(self):
        self.play_outro()
