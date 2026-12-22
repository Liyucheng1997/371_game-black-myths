#include "TMPC.h"
#include "TMBoss.h"
#include "TMFX.h"
#include "TMHero.h"
#include "TMShots.h"
#include "TMWorld.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

ATMPC::ATMPC() { PrimaryActorTick.bTickEvenWhenPaused = true; bShowMouseCursor = false; bAutoManageActiveCameraTarget = false; }
ATMPC* ATMPC::Get(const UObject* O) { return O && O->GetWorld() ? Cast<ATMPC>(O->GetWorld()->GetFirstPlayerController()) : nullptr; }
static FVector W3(double X, double Y, double Z) { return ATMWorld::W(X, Y, Z); }

void ATMPC::BeginPlay()
{
	Super::BeginPlay(); if (ATMShots::Requested()) { SetActorTickEnabled(false); return; } Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->bConstrainAspectRatio = false; SetViewTarget(Cam); SetInputMode(FInputModeGameOnly()); FParse::Value(FCommandLine::Get(), TEXT("TMTest="), Test); FParse::Value(FCommandLine::Get(), TEXT("TMRec="), Rec); FParse::Value(FCommandLine::Get(), TEXT("TMRecA="), RecA); FParse::Value(FCommandLine::Get(), TEXT("TMRecB="), RecB);
	auto Lt = [this](FLinearColor C, float I) { UPointLightComponent* L = NewObject<UPointLightComponent>(Cam); L->SetupAttachment(Cam->GetRootComponent()); L->SetUsingAbsoluteLocation(true); L->IntensityUnits = ELightUnits::Candelas; L->SetLightColor(C); L->SetIntensity(I); L->SetAttenuationRadius(1100); L->SetSourceRadius(45); L->SetSoftSourceRadius(60); L->SetCastShadows(false); L->SetVolumetricScatteringIntensity(0); L->SetLightingChannels(false, true, false); L->SetIndirectLightingIntensity(0); L->RegisterComponent(); return L; }; Fill = Lt(FLinearColor(.80f, .88f, 1.f), .42f); Rim = Lt(FLinearColor(1.f, .74f, .46f), 1.5f);
	Spawn(); if (GetWorld()->GetGameViewport()) { SAssignNew(Hud, STMHud).PC(this); GetWorld()->GetGameViewport()->AddViewportWidgetContent(Hud.ToSharedRef(), 5); }
	Calm = FTMAudio::Loop2D(this, "MusicCalm_Loop", .001f); War = FTMAudio::Loop2D(this, "MusicBattle_Loop", .001f); Air = FTMAudio::Loop2D(this, "Forest_Loop", .5f); if (Test == TEXT("fight") || Test == TEXT("moves") || Test == TEXT("boss")) { Go(ETMState::Fight); Black = 0; } else if (Test == TEXT("intro")) Go(ETMState::Intro); else Go(ETMState::Title);
}
void ATMPC::EndPlay(const EEndPlayReason::Type R) { if (Hud && GetWorld() && GetWorld()->GetGameViewport()) GetWorld()->GetGameViewport()->RemoveViewportWidgetContent(Hud.ToSharedRef()); Super::EndPlay(R); }
void ATMPC::Spawn()
{
	for (TActorIterator<ATMClone> It(GetWorld()); It; ++It) It->Destroy(); if (Hero) Hero->Destroy(); if (Boss) Boss->Destroy(); FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	auto At = [this](double X, double Y, float H) { FVector P = W3(X, Y, 1.5); P.Z = ATMWorld::Ground(this, P) + H + 2; return P; }; Hero = GetWorld()->SpawnActor<ATMHero>(At(0, -14, 92), FRotator(0, -90, 0), S); Boss = GetWorld()->SpawnActor<ATMBoss>(At(0, 6.5, 130), FRotator(0, 90, 0), S); Hero->Foe = Boss; Boss->Foe = Hero; HpLag = BossLag = 1; if (ATMWorld* W = ATMWorld::Get(this)) W->SetPhase(0);
}
void ATMPC::Go(ETMState S)
{
	State = S; ST = 0; Shot = -1; UGameplayStatics::SetGlobalTimeDilation(this, 1); Hero->bControl = S == ETMState::Fight; Hero->bStroll = false; Hero->bLock = bLock;
	if (S == ETMState::Title) { Bars = 1; HudA = 0; BlackWant = 0; } if (S == ETMState::Intro) { BlackWant = 0; Hero->SetActorHiddenInGame(true); Boss->SetActorHiddenInGame(true); FTMAudio::UI(this, "Bell", .8f); } if (S == ETMState::Fight) { Hero->SetActorHiddenInGame(false); Boss->SetActorHiddenInGame(false); if (Hero->Cur() == "Enter") Hero->An()->Stop(.3f); Boss->Wake(); Yaw = -90; Pitch = -7; Piv = Hero->GetActorLocation(); BlackWant = 0; bLock = Hero->bLock = true; } EndT = 0;
}
void ATMPC::OnHeroDead() { State = ETMState::Dead; ST = 0; FTMAudio::UI(this, "Gong", .8f, .7f); }
void ATMPC::OnBossDead() { State = ETMState::Won; ST = 0; SlowMo = .22f; ATMFX::Shake(1); Hero->bInvul = true; Hero->Stick = FVector2D::ZeroVector; if (ATMWorld* W = ATMWorld::Get(this)) W->SetPhase(0); }
void ATMPC::OnPhase2() { FTMAudio::At(this, "Roar", Boss->Head(), 1, .85f, 14000); }
void ATMPC::OnDamage(float D, const FVector& At, bool b) { Dmg.Add({ At, D, 0, b }); HitT = 1; }

void ATMPC::SetCam(const FVector& P, const FRotator& R, float F, float Focus, float Fstop)
{
	CP = P; CR = R; Fov = F; const float T = GetWorld()->GetRealTimeSeconds(), Tr = FMath::Square(ATMFX::Trauma); auto N = [T](float s) { return FMath::PerlinNoise1D(T * 17 + s * 31.7f); }; const FVector Hand(FMath::PerlinNoise1D(T * .31f) * 1.6f, FMath::PerlinNoise1D(T * .37f + 9) * 1.6f, FMath::PerlinNoise1D(T * .43f + 5) * 1.4f);
	Cam->SetActorLocationAndRotation(P + R.RotateVector(FVector(0, N(1), N(2)) * 11 * Tr) + Hand, R + FRotator(N(3) * 1.7f * Tr, N(4) * 1.7f * Tr, N(5) * 3.0f * Tr)); UCameraComponent* C = Cam->GetCameraComponent(); C->SetFieldOfView(F - ATMFX::Punch);
	{ const FVector Sj = State == ETMState::Intro && Shot == 3 && Boss ? Boss->GetActorLocation() : Hero ? Hero->GetActorLocation() : P; const FRotator Yw(0, R.Yaw, 0); if (Fill) Fill->SetWorldLocation(Sj + Yw.RotateVector(FVector(-260, -190, 210))); if (Rim) Rim->SetWorldLocation(Sj + Yw.RotateVector(FVector(290, 240, 260))); }
	C->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = C->PostProcessSettings.bOverride_DepthOfFieldFstop = Focus > 0; C->PostProcessSettings.DepthOfFieldFocalDistance = Focus; C->PostProcessSettings.DepthOfFieldFstop = Fstop;
}

struct FTake { float Len; FVector P0, P1, T0, T1; float F0, F1; int32 On; float Fstop; };      // On: 0 fixed target, 1 follow hero, 2 follow boss
void ATMPC::Film(float Dt)
{
	static const TArray<FTake> Title = { { 16, { 3.2, -47, -.9 }, { 1.4, -37, .6 }, { -.5, -24, 5.2 }, { 0, 10, 6.5 }, 58, 54, 0, 5.6f }, { 14, { 9, -20, 1.6 }, { 6, -19, 2.6 }, { -40, 86, 36 }, { -46, 86, 40 }, 46, 42, 0, 8 }, { 14, { -7.5, 9.8, 1.0 }, { -4.2, 9.4, 1.3 }, { -1.2, 12.4, 1.2 }, { 0, 12.2, 1.4 }, 44, 44, 0, 2.2f }, { 14, { 15, -13, 1.2 }, { 12, -15, 2.2 }, { -10, 16, 5 }, { -6, 20, 6 }, 60, 56, 0, 5.6f } };
	static const TArray<FTake> Intro = { { 4.6f, { .4, -45, -.6 }, { .2, -35, 2.2 }, { 0, -20, 4.8 }, { 0, 20, 7.5 }, 60, 56, 0, 5.6f }, { 3.6f, { 7, -17, 1.8 }, { 8.6, -18, 2.2 }, { -42, 86, 32 }, { -46, 86, 44 }, 40, 37, 0, 8 }, { 4.7f, { 2.3, 4.7, -.68 }, { 1.0, 3.7, .10 }, { 0, 0, .05 }, { 0, 0, .52 }, 52, 40, 1, 2.8f }, { 6.6f, { -2.9, -6.2, -1.05 }, { -1.3, -4.7, -.25 }, { 0, 0, .1 }, { 0, 0, 1.15 }, 46, 42, 2, 2.8f } };
	const TArray<FTake>& L = State == ETMState::Title ? Title : Intro; float T = ST; int32 i = 0; float Tot = 0; for (auto& X : L) Tot += X.Len; if (State == ETMState::Title) T = FMath::Fmod(T, Tot); while (i < L.Num() - 1 && T > L[i].Len) { T -= L[i].Len; ++i; } const FTake& K = L[i]; const float u = FMath::Clamp(T / K.Len, 0.f, 1.f), e = FMath::InterpEaseInOut(0.f, 1.f, u, 1.6f);
	if (Shot != i) { Shot = i; if (State == ETMState::Intro) { if (i == 0) Card(TEXT("黑風山"), TEXT("觀 音 禪 院 遺 址"), 4.2f); if (i == 2) { Hero->SetActorHiddenInGame(false); Hero->SetActorLocation(W3(0, -14, 0) + FVector(0, 0, 100)); Hero->An()->bTeleported = true; Hero->Do("Enter"); } if (i == 3) { Hero->SetActorHiddenInGame(false); Boss->SetActorHiddenInGame(false); Boss->Do("Rise"); Boss->bInvul = true; Card(TEXT("避水金睛獸"), TEXT("占 寺 為 王"), 4.4f); } } }
	if (State == ETMState::Intro) { Hero->FaceWant = -90; if (i == 3 && T > 3.0f && T - Dt <= 3.0f) Boss->Do("Roar"); if (ST > Tot) { MixP = CP; MixR = CR; MixF = Fov; Mix = 1; Go(ETMState::Fight); return; } }
	if (State == ETMState::Title) { const float ed = FMath::Min(T, K.Len - T); BlackWant = ed < .55f ? 1 : 0; }
	const FVector O = K.On == 1 ? Hero->GetActorLocation() : K.On == 2 ? Boss->GetActorLocation() : FVector::ZeroVector; const FVector P = O + W3(FMath::Lerp(K.P0.X, K.P1.X, e), FMath::Lerp(K.P0.Y, K.P1.Y, e), FMath::Lerp(K.P0.Z, K.P1.Z, e)), Q = O + W3(FMath::Lerp(K.T0.X, K.T1.X, e), FMath::Lerp(K.T0.Y, K.T1.Y, e), FMath::Lerp(K.T0.Z, K.T1.Z, e)); SetCam(P, (Q - P).Rotation(), FMath::Lerp(K.F0, K.F1, e), FMath::Min(FVector::Dist(P, Q), 6000.0), K.Fstop);
}

void ATMPC::Follow(float Dt)
{
	const float Rd = FApp::GetDeltaTime(); const FVector H = Hero->GetActorLocation(); const FVector Pw = H + FVector(0, 0, 52); Piv.X = FMath::FInterpTo(Piv.X, Pw.X, Rd, 11.f); Piv.Y = FMath::FInterpTo(Piv.Y, Pw.Y, Rd, 11.f); Piv.Z = FMath::FInterpTo(Piv.Z, Pw.Z, Rd, 6.f); float Dw = 440, Fw = 66, Sh = 42; const bool bL = bLock && Boss && (!Boss->bDead || Boss->DeadT < 3) && State != ETMState::Dead;
	if (bL)
	{
		const FVector D = Boss->GetActorLocation() - H; const float L = D.Size2D(); const float Yw = D.Rotation().Yaw + FMath::GetMappedRangeValueClamped(FVector2D(200, 900), FVector2D(-15, -6), L), Pt = FMath::GetMappedRangeValueClamped(FVector2D(180, 1200), FVector2D(-11.5, -4.5), L); Yaw += FMath::FindDeltaAngleDegrees(Yaw, Yw) * (1 - FMath::Exp(-Rd * 4.2f)); Pitch = FMath::FInterpTo(Pitch, Pt, Rd, 3.f); Dw = FMath::GetMappedRangeValueClamped(FVector2D(150, 900), FVector2D(455, 430), L); Fw = 68; if (State == ETMState::Won) { Dw = 330; Fw = 52; Pitch = FMath::FInterpTo(Pitch, -2.f, Rd, 2.f); }
	}
	if (State == ETMState::Dead) { Dw = 300 + ST * 26; Pitch = FMath::FInterpTo(Pitch, -34.f, Rd, .8f); Yaw += Rd * 4; Fw = 56; } if (Hero->bCharging) { Dw -= 70 + 12 * Hero->Focus; Fw -= 5; } if (Hero->bSprint && Hero->GetVelocity().Size2D() > 560) { Fw += 5; Dw += 25; } if (Hero->SlowT > 0) Fw -= 6;
	Dist = FMath::FInterpTo(Dist, Dw, Rd, 4.f); const FRotator R(Pitch, Yaw, 0); const FVector Fo = Piv + R.RotateVector(FVector(0, Sh, 0)); FVector P = Fo - R.Vector() * Dist; FHitResult Hit; FCollisionQueryParams Q(NAME_None, false, Hero); Q.AddIgnoredActor(Boss); if (GetWorld()->SweepSingleByObjectType(Hit, Fo, P, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(18), Q)) P = Hit.Location; FRotator Rr = R; float Ff = FMath::FInterpTo(Fov, Fw, Rd, 5.f);
	if (Mix > 0) { Mix = FMath::Max(0.f, Mix - Rd / 1.5f); const float e = FMath::InterpEaseInOut(0.f, 1.f, Mix, 2.f); P = FMath::Lerp(P, MixP, e); Rr = FQuat::Slerp(R.Quaternion(), MixR.Quaternion(), e).Rotator(); Ff = FMath::Lerp(Fw, MixF, e); } SetCam(P, Rr, Ff);
}

void ATMPC::Input(float Dt)
{
	auto Hit = [this](const FKey& K) { return WasInputKeyJustPressed(K); }; auto Rel = [this](const FKey& K) { return WasInputKeyJustReleased(K); }; auto Dn = [this](const FKey& K) { return IsInputKeyDown(K); };
	if (Hit(EKeys::Escape)) { if (State == ETMState::Fight) { bPaused = !bPaused; UGameplayStatics::SetGamePaused(this, bPaused); } else ConsoleCommand(TEXT("quit")); } if (bPaused) { if (Hit(EKeys::Q) || Hit(EKeys::Gamepad_Special_Left)) ConsoleCommand(TEXT("quit")); return; }
	const bool bAny = Hit(EKeys::Enter) || Hit(EKeys::SpaceBar) || Hit(EKeys::LeftMouseButton) || Hit(EKeys::Gamepad_FaceButton_Bottom); if (State == ETMState::Title) { if (bAny && ST > 1) { FTMAudio::UI(this, "UiOk", .8f); Go(ETMState::Intro); } return; } if (State == ETMState::Intro) { if (bAny && ST > 1) { MixP = CP; MixR = CR; MixF = Fov; Mix = 1; CardT = CardLen; Boss->An()->Stop(.3f); Hero->SetActorLocation(W3(0, -14, 0) + FVector(0, 0, 100)); Go(ETMState::Fight); } return; }
	if ((State == ETMState::Dead || State == ETMState::Won) && ST > 3.5f && bAny) { ++Tries; Spawn(); Go(State == ETMState::Dead ? ETMState::Fight : ETMState::Title); Black = 1; return; }
	float Lx = 0, Ly = 0, Rx = 0, Ry = 0, Mx = 0, My = 0; GetInputAnalogStickState(EControllerAnalogStick::CAS_LeftStick, Lx, Ly); GetInputAnalogStickState(EControllerAnalogStick::CAS_RightStick, Rx, Ry); GetInputMouseDelta(Mx, My); FVector2D S(float(Dn(EKeys::D)) - float(Dn(EKeys::A)) + Lx, float(Dn(EKeys::W)) - float(Dn(EKeys::S)) + Ly); if (S.Size() > 1) S.Normalize(); Hero->Stick = S; Hero->CamYaw = Yaw; Hero->bLock = bLock && !Boss->bDead;
	const float Rd = FApp::GetDeltaTime(); if (!bLock || Boss->bDead) { Yaw += Mx * 1.6f + Rx * Rd * 170; Pitch = FMath::Clamp(Pitch + My * 1.3f + Ry * Rd * 110, -58.f, 34.f); } else { Yaw += Mx * .5f; Pitch += My * .3f; }
	Hero->bSprint = Dn(EKeys::LeftShift) || Dn(EKeys::Gamepad_LeftThumbstick) || Dn(EKeys::Gamepad_RightShoulder); if (Hit(EKeys::LeftMouseButton) || Hit(EKeys::J) || Hit(EKeys::Gamepad_FaceButton_Left)) Hero->Light(); if (Hit(EKeys::RightMouseButton) || Hit(EKeys::K) || Hit(EKeys::Gamepad_FaceButton_Top)) Hero->HeavyDown(); if (Rel(EKeys::RightMouseButton) || Rel(EKeys::K) || Rel(EKeys::Gamepad_FaceButton_Top)) Hero->HeavyUp();
	if (Hit(EKeys::SpaceBar) || Hit(EKeys::Gamepad_FaceButton_Right)) Hero->Dodge(); if (Hit(EKeys::LeftControl) || Hit(EKeys::Gamepad_FaceButton_Bottom)) Hero->JumpNow(); if (Hit(EKeys::One) || Hit(EKeys::F) || Hit(EKeys::Gamepad_LeftTrigger)) Hero->Spell(); if (Hit(EKeys::Two) || Hit(EKeys::G) || Hit(EKeys::Gamepad_RightTrigger)) Hero->Clones(); if (Hit(EKeys::R) || Hit(EKeys::Gamepad_LeftShoulder)) Hero->Drink(); if (Hit(EKeys::Q) || Hit(EKeys::MiddleMouseButton) || Hit(EKeys::Gamepad_RightThumbstick)) bLock = !bLock;
}

void ATMPC::Sound(float Dt)
{
	const float Rd = FApp::GetDeltaTime(); float Cw = State == ETMState::Title ? .75f : State == ETMState::Intro ? .55f : State == ETMState::Fight ? 0 : State == ETMState::Won && ST > 5 ? .6f : .0f, Ww = State == ETMState::Fight ? .52f : 0; if (Hero && Hero->SlowT > 0) Ww *= .35f; VolC = FMath::FInterpTo(VolC, Cw, Rd, 1.2f); VolW = FMath::FInterpTo(VolW, Ww, Rd, Ww > 0 ? 2.f : 1.4f); if (Calm) Calm->SetVolumeMultiplier(FMath::Max(.0011f, VolC)); if (War) { War->SetVolumeMultiplier(FMath::Max(.0011f, VolW)); War->SetPitchMultiplier(Boss && Boss->Phase == 2 ? 1.06f : 1.f); }
}

void ATMPC::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt); if (!Hero || !Boss || !Hero->An() || !Boss->An()) return; const float Rd = FApp::GetDeltaTime(); if (!bPaused) ST += Rd; ToastT -= Rd; CardT += Rd; HitT = FMath::Max(0.f, HitT - Rd); for (FDmg& D : Dmg) D.Age += Rd; Dmg.RemoveAll([](const FDmg& D) { return D.Age > 1.f; });
	int32 Vx = 0, Vy = 0; GetViewportSize(Vx, Vy); if (Vy > 0 && Vy != LastH) { LastH = Vy; ConsoleCommand(FString::Printf(TEXT("r.ScreenPercentage %d"), FMath::RoundToInt(FMath::Clamp(118000.f / Vy, 50.f, 100.f) * (Vy <= 1100 ? .72f : 1.f)))); }      // about 1200 lines internally, TSR does the rest
	if (Test.IsEmpty()) Input(Dt); else Auto(Dt); if (bPaused) return; if (State == ETMState::Title || State == ETMState::Intro) Film(Dt); else if (Test == TEXT("moves") || Test == TEXT("boss")) { ATMFighter* F = Test == TEXT("moves") ? (ATMFighter*)Hero : (ATMFighter*)Boss; float D = 520, Az = 35; FParse::Value(FCommandLine::Get(), TEXT("TMDist="), D); FParse::Value(FCommandLine::Get(), TEXT("TMAz="), Az); const FVector P0 = F->GetActorLocation() + FVector(0, 0, D * .015f); const FVector P = P0 + FRotator(6, F->Facing + Az, 0).Vector() * D; SetCam(P, (P0 - P).Rotation(), 42); HudA = 0; Bars = 0; } else Follow(Dt); Sound(Dt);
	Black = FMath::FInterpConstantTo(Black, BlackWant, Rd, 1.8f); Bars = FMath::FInterpTo(Bars, State == ETMState::Fight || State == ETMState::Dead ? 0.f : 1.f, Rd, 3.f); HudA = FMath::FInterpTo(HudA, State == ETMState::Fight ? 1.f : 0.f, Rd, 3.f); HpLag = FMath::FInterpTo(HpLag, Hero->HP / Hero->MaxHP, Rd, 2.4f); BossLag = FMath::FInterpTo(BossLag, Boss->HP / Boss->MaxHP, Rd, 2.4f);
	float Dl = 1; if (State == ETMState::Won) { SlowMo = ST < 1.7f ? .22f : FMath::FInterpTo(SlowMo, 1.f, Rd, 2.f); Dl = SlowMo; } else if (State == ETMState::Dead) Dl = ST < 1.2f ? .35f : 1; else if (Hero->SlowT > 0) Dl = .30f; const float Cur = UGameplayStatics::GetGlobalTimeDilation(this), Nw = FMath::FInterpTo(Cur, Dl, Rd, Dl < Cur ? 30.f : 9.f); if (FMath::Abs(Nw - Cur) > .001f) UGameplayStatics::SetGlobalTimeDilation(this, Nw);
	if (State == ETMState::Won && ST > 2.2f && ST - Rd <= 2.2f) { Card(TEXT("降 服"), TEXT("避 水 金 睛 獸"), 6.5f); FTMAudio::UI(this, "Victory", .9f); Hero->bControl = false; Hero->bCharging = false; Hero->Do("Win"); } if (State == ETMState::Dead && ST > 1.4f && ST - Rd <= 1.4f) Card(TEXT("身 死"), TEXT("按 任 意 键 再 战"), 60);
	if (ATMWorld* W = ATMWorld::Get(this)) { FPostProcessSettings& S = W->Post->Settings; const float H = ATMFX::Hurt, G = ATMFX::Focus, Lo = State == ETMState::Fight ? FMath::Clamp(1 - Hero->HP / Hero->MaxHP / .3f, 0.f, 1.f) * (.6f + .4f * FMath::Sin(ST * 5)) : 0; const float Gry = State == ETMState::Dead ? FMath::Min(1.f, ST * .5f) : 0; S.VignetteIntensity = .42f + H * .28f + Lo * .35f + G * .35f; S.bOverride_ColorGain = true; S.ColorGain = FVector4(1 + G * .06f, 1 - H * .13f - Lo * .08f, 1 - H * .16f - Lo * .10f - G * .12f, 1); const float Sa = 1 - .8f * Gry - G * .25f; S.ColorSaturation = FVector4(.90f * Sa, .92f * Sa, .94f * Sa, 1); S.SceneFringeIntensity = .35f + 1.3f * H + 1.f * G + 1.2f * ATMFX::Trauma; }
	if (Rec > 0 && TestT > RecA && TestT < RecB) { const FString F = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Rec/f%05d.png"), RecN++)); FScreenshotRequest::RequestScreenshot(F, true, false); }
}

/** plays the demo by itself so that a build can be checked from the command line */
void ATMPC::Auto(float Dt)
{
	const float Rd = FApp::GetDeltaTime(); TestT += Rd; float Len = 60; FParse::Value(FCommandLine::Get(), TEXT("TMLen="), Len); if (TestT > Len) { UE_LOG(LogTemp, Display, TEXT("TM test end state %d hero %.0f boss %.0f"), int32(State), Hero->HP, Boss->HP); FGenericPlatformMisc::RequestExit(false); return; }
	float Ev = 2; FParse::Value(FCommandLine::Get(), TEXT("TMPic="), Ev); if (Rec == 0 && TestT > 7 && TestT > NextPic) { NextPic = FMath::Max(NextPic, 7.f) + Ev; const FString F = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Shots/%s_%02d.png"), *Test, PicN++)); FScreenshotRequest::RequestScreenshot(F, true, false); UE_LOG(LogTemp, Display, TEXT("TM test pic %d t %.1f hero %.0f %s spd %.0f boss %.0f %s dist %.0f fps %.0f"), PicN - 1, TestT, Hero->HP, *Hero->Cur().ToString(), Hero->GetVelocity().Size2D(), Boss->HP, *Boss->Cur().ToString(), Hero->DistTo(Boss), 1 / FMath::Max(Rd, .001f)); }
	if (State == ETMState::Title || State == ETMState::Intro) return; Hero->CamYaw = Yaw; Hero->bLock = bLock; Hero->Stick = FVector2D::ZeroVector;
	if (Test == TEXT("moves") || Test == TEXT("boss")) { ATMFighter* F = Test == TEXT("moves") ? (ATMFighter*)Hero : (ATMFighter*)Boss; Boss->bActive = false; Hero->bInvul = Boss->bInvul = true; if (TestT - Rd <= 0) { (Test == TEXT("moves") ? (ATMFighter*)Boss : (ATMFighter*)Hero)->SetActorLocation(W3(-15, -14, 3)); F->SetActorLocation(W3(0, -4, 0) + FVector(0, 0, 150)); F->Facing = F->FaceWant = 90; Hero->bLock = bLock = false; } Hero->bLock = false; F->FaceWant = 90; FString Only; FParse::Value(FCommandLine::Get(), TEXT("TMMove="), Only); TArray<FString> L; Only.ParseIntoArray(L, TEXT("+")); TArray<FName> N; if (L.Num()) for (auto& S : L) N.Add(FName(*S)); else F->Kit.Moves.GenerateKeyArray(N); if (TestT > 7 && F->An()->Done()) { AutoT += Rd; if (AutoT > .5f && MoveI < N.Num()) { AutoT = 0; UE_LOG(LogTemp, Display, TEXT("TM test move %s at %.2f"), *N[MoveI].ToString(), TestT); F->Do(N[MoveI++]); } } return; }
	// fight: keep close, chain light blows, dodge most wind-ups, smash on a stagger, use spells and the gourd
	AutoT -= Rd; const float D = Hero->DistTo(Boss) - Boss->Radius; if (Hero->bDead || State != ETMState::Fight) return; const FTMMove* M = Boss->An()->Move; bool bThreat = false; if (M && !Boss->SealT) for (const FTMHit& H : M->Hits) bThreat |= Boss->An()->T > H.T0 - .22f * M->RateAt(Boss->An()->T) && Boss->An()->T < H.T1 && D < H.Reach + (H.bAoe ? H.Radius : 60);
	if (Hero->bCharging) { HoldT -= Rd; if (HoldT <= 0) Hero->HeavyUp(); return; } if (bThreat && Hero->DodgeT > .6f && AutoT <= 0) { AutoT = .25f; if (FMath::FRand() < .93f) { Hero->Stick = FVector2D(FMath::RandBool() ? 1 : -1, -.2f); Hero->Dodge(); return; } }
	if (Hero->HP < 110 && Hero->Gourd > 0 && D > 200) { Hero->Drink(); return; } if (Boss->Stagger > .8f || Boss->SealT > 1) { if (Hero->Focus >= 1 && D < 190 && Hero->CanCancel()) { HoldT = .7f; Hero->HeavyDown(); return; } } if (TestT > 16 && Hero->SpellCd <= 0 && D < 500 && AutoT <= 0) { AutoT = .4f; Hero->Spell(); } if (TestT > 24 && Hero->CloneCd <= 0 && AutoT <= 0) { AutoT = .4f; Hero->Clones(); }
	if (D > 165) { Hero->Stick = FVector2D(.15f, 1); Hero->bSprint = D > 500; } else if (!bThreat && AutoT <= 0 && (Hero->Stam > 42 || (Hero->Combo > 0 && Hero->Stam > 22))) { AutoT = .10f; Hero->Light(); } else if (Hero->Stam < 42 && !Hero->An()->Move) Hero->Stick = FVector2D(FMath::Sin(TestT * .7f) > 0 ? 1.f : -1.f, D < 260 ? -.55f : .1f); if (Hero->Focus >= 3 && D < 420 && Hero->CanCancel() && !bThreat && AutoT <= 0) { HoldT = .45f; Hero->HeavyDown(); }
}
