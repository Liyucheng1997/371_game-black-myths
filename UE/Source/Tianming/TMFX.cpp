#include "TMFX.h"
#include "TMWorld.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"

float ATMFX::Trauma = 0, ATMFX::Punch = 0, ATMFX::Hurt = 0, ATMFX::Focus = 0;
static UMaterialInterface* Mt(const TCHAR* N) { return LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Tianming/Materials/%s.%s"), N, N)); }
static float Rn(float A, float B) { return FMath::FRandRange(A, B); }
ATMFX* ATMFX::Get(const UObject* O) { static TWeakObjectPtr<ATMFX> C; UWorld* W = O ? O->GetWorld() : nullptr; if (C.IsValid() && C->GetWorld() == W) return C.Get(); if (W) for (TActorIterator<ATMFX> It(W); It; ++It) { C = *It; return *It; } return nullptr; }
ATMFX::ATMFX() { PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup = TG_PostUpdateWork; RootComponent = CreateDefaultSubobject<USceneComponent>("Root"); }
void ATMFX::BeginPlay()
{
	Super::BeginPlay(); Trauma = Punch = Hurt = Focus = 0; UStaticMesh* Q = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Tianming/Meshes/fx/SM_FXQuad.SM_FXQuad"));
	auto Mk = [&](UMaterialInterface* Ma, TArray<TObjectPtr<UStaticMeshComponent>>& L, TArray<TObjectPtr<UMaterialInstanceDynamic>>& D) { UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true); C->SetStaticMesh(Q); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetVisibility(false); C->bAffectDistanceFieldLighting = false; C->RegisterComponent(); L.Add(C); UMaterialInstanceDynamic* I = Ma ? UMaterialInstanceDynamic::Create(Ma, this) : nullptr; if (I) C->SetMaterial(0, I); D.Add(I); };
	UMaterialInterface *P = Mt(TEXT("M_Puff")), *S = Mt(TEXT("M_Streak")), *R = Mt(TEXT("M_Ring")), *Se = Mt(TEXT("M_Seal"));
	for (int32 i = 0; i < 260; ++i) { Mk(P, PuffC, PuffM); Puffs.AddDefaulted(); } for (int32 i = 0; i < 220; ++i) { Mk(S, StreakC, StreakM); Streaks.AddDefaulted(); } for (int32 i = 0; i < 14; ++i) { Mk(R, RingC, RingM); Rings.AddDefaulted(); SealM.Add(Se ? UMaterialInstanceDynamic::Create(Se, this) : nullptr); }
	for (int32 i = 0; i < 8; ++i) { UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetupAttachment(RootComponent); L->SetUsingAbsoluteLocation(true); L->IntensityUnits = ELightUnits::Candelas; L->SetCastShadows(i < 2); L->SetVisibility(false); L->SetVolumetricScatteringIntensity(2); L->RegisterComponent(); Lights.Add(L); LightT.Add(FVector(0, 1, 0)); }
}
void ATMFX::Puff(const FVector& P, const FVector& V, float L, float S0, float S1, float A, const FLinearColor& C, float G, float Gr, float Dr) { Puffs[NP] = { P, V, 0, L, S0, S1, A, G, Gr, Dr }; if (PuffM[NP]) { PuffM[NP]->SetVectorParameterValue("Color", C); PuffM[NP]->SetScalarParameterValue("Seed", FMath::FRand() * 50); } NP = (NP + 1) % Puffs.Num(); }
void ATMFX::Streak(const FVector& A, const FVector& V, float L, float W, const FLinearColor& C, float G, float Ln) { Streaks[NS] = { A, V, 0, L, W, G, Ln }; if (StreakM[NS]) StreakM[NS]->SetVectorParameterValue("Color", C); NS = (NS + 1) % Streaks.Num(); }
void ATMFX::Ring(const FVector& P, float S, float L, float Op, const FLinearColor& C)
{
	FRing& R = Rings[NR]; R = FRing(); R.Age = 0; R.Life = L; R.S = S; R.Op = Op; UStaticMeshComponent* M = RingC[NR]; M->SetMaterial(0, RingM[NR]); M->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXZ(FVector::UpVector, FVector::ForwardVector).ToQuat(), P + FVector(0, 0, 8), FVector(1, S / 50, S / 50))); if (RingM[NR]) { RingM[NR]->SetVectorParameterValue("Color", C); RingM[NR]->SetScalarParameterValue("Seed", FMath::FRand() * 9); } NR = (NR + 1) % Rings.Num();
}
void ATMFX::Seal(AActor* To, float L) { for (int32 k = 0; k < 4; ++k) { FRing& R = Rings[NR]; R = FRing(); R.Age = 0; R.Life = L; R.S = 260 - k * 34; R.bSeal = true; R.To = To; R.Off = FVector(0, 0, k == 0 ? 6 : -20 + 75 * k); R.Spin = (k % 2 ? -1 : 1) * (40 + 22 * k); RingC[NR]->SetMaterial(0, SealM[NR]); NR = (NR + 1) % Rings.Num(); } }
void ATMFX::SealOff() { for (FRing& R : Rings) if (R.bSeal) R.Life = FMath::Min(R.Life, R.Age + .25f); }
void ATMFX::Crack(const FVector& P, float S, float Hot)
{
	UDecalComponent* D; int32 i; if (Decals.Num() < 24) { D = NewObject<UDecalComponent>(this); D->SetupAttachment(RootComponent); D->SetUsingAbsoluteLocation(true); D->SetUsingAbsoluteRotation(true); D->RegisterComponent(); i = Decals.Add(D); DecalM.Add(UMaterialInstanceDynamic::Create(Mt(TEXT("M_Crack")), this)); DecalAge.Add(0); D->SetDecalMaterial(DecalM[i]); } else { i = ND; D = Decals[i]; ND = (ND + 1) % Decals.Num(); }
	DecalAge[i] = 0; D->DecalSize = FVector(60, S, S); D->SetWorldLocationAndRotation(P, FRotator(-90, Rn(0, 360), 0)); DecalM[i]->SetScalarParameterValue("Seed", Rn(0, 40)); DecalM[i]->SetScalarParameterValue("Hot", Hot); DecalM[i]->SetScalarParameterValue("Opacity", 1); D->MarkRenderStateDirty();
}
void ATMFX::Flash(const FVector& P, const FLinearColor& C, float I, float R, float L) { UPointLightComponent* X = Lights[NL]; LightT[NL] = FVector(L, L, I); X->SetWorldLocation(P); X->SetLightColor(C); X->SetIntensity(I); X->SetAttenuationRadius(R); X->SetVisibility(true); NL = (NL + 1) % Lights.Num(); }

void ATMFX::Tick(float Dt)
{
	Super::Tick(Dt); const APlayerCameraManager* Cm = UGameplayStatics::GetPlayerCameraManager(this, 0); if (!Cm) return; const FVector E = Cm->GetCameraLocation(); const float Rd = FApp::GetDeltaTime(); Trauma = FMath::Max(0.f, Trauma - Rd * 1.7f); Punch = FMath::FInterpTo(Punch, 0.f, Rd, 8.f); Hurt = FMath::Max(0.f, Hurt - Rd * 1.3f); Focus = FMath::Max(0.f, Focus - Rd * 1.1f);
	for (int32 i = 0; i < Puffs.Num(); ++i)
	{
		FPuff& P = Puffs[i]; UStaticMeshComponent* C = PuffC[i]; if (P.Age >= P.Life) { if (C->IsVisible()) C->SetVisibility(false); continue; } P.Age += Dt; const float t = FMath::Min(P.Age / P.Life, 1.f); P.V *= FMath::Exp(-Dt * P.Drag); P.V.Z -= P.Grav * Dt; P.P += P.V * Dt; const float S = FMath::Lerp(P.S0, P.S1, FMath::Sqrt(t)) / 100; const FVector N = (E - P.P).GetSafeNormal();
		C->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXZ(N, FVector::UpVector).ToQuat(), P.P, FVector(1, S, S))); if (UMaterialInstanceDynamic* M = PuffM[i]) { M->SetScalarParameterValue("Opacity", P.A * FMath::Min(1.f, t * 9) * FMath::Square(1 - t)); M->SetScalarParameterValue("Glow", P.Glow * FMath::Square(1 - t)); M->SetScalarParameterValue("Age", t); } if (!C->IsVisible()) C->SetVisibility(true);
	}
	for (int32 i = 0; i < Streaks.Num(); ++i)
	{
		FStreak& P = Streaks[i]; UStaticMeshComponent* C = StreakC[i]; if (P.Age >= P.Life) { if (C->IsVisible()) C->SetVisibility(false); continue; } P.Age += Dt; const float t = FMath::Min(P.Age / P.Life, 1.f); P.V.Z -= P.Grav * Dt; P.V *= FMath::Exp(-Dt * 1.2f); P.A += P.V * Dt; const FVector B = P.A - P.V * P.Len, D = B - P.A; const float L = D.Size(); if (L < .1f) continue;
		const FVector Z = D / L, N = FVector::VectorPlaneProject(E - P.A, Z).GetSafeNormal(); C->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXZ(N, Z).ToQuat(), (P.A + B) * .5f, FVector(1, P.W / 100, L / 100))); if (StreakM[i]) StreakM[i]->SetScalarParameterValue("Opacity", 1 - t * t); if (!C->IsVisible()) C->SetVisibility(true);
	}
	for (int32 i = 0; i < Rings.Num(); ++i)
	{
		FRing& R = Rings[i]; UStaticMeshComponent* C = RingC[i]; if (R.Age >= R.Life) { if (C->IsVisible()) C->SetVisibility(false); continue; } R.Age += Dt; const float t = FMath::Min(R.Age / R.Life, 1.f);
		if (R.bSeal) { const FVector P = R.To.IsValid() ? R.To->GetActorLocation() + R.Off : C->GetComponentLocation(); const float In = FMath::Min(1.f, R.Age * 5), Sc = R.S / 100 * (1.9f - .9f * FMath::InterpEaseOut(0.f, 1.f, In, 3.f)); C->SetWorldTransform(FTransform(FQuat(FVector::UpVector, FMath::DegreesToRadians(R.Spin * R.Age)) * FRotationMatrix::MakeFromXZ(FVector::UpVector, FVector::ForwardVector).ToQuat(), P, FVector(1, Sc, Sc))); if (SealM[i]) SealM[i]->SetScalarParameterValue("Opacity", In * FMath::Clamp((R.Life - R.Age) * 4, 0.f, 1.f)); }
		else if (RingM[i]) { RingM[i]->SetScalarParameterValue("Radius", FMath::Pow(t, .45f) * .92f); RingM[i]->SetScalarParameterValue("Opacity", R.Op * FMath::Square(1 - t)); } if (!C->IsVisible()) C->SetVisibility(true);
	}
	for (int32 i = 0; i < DecalAge.Num(); ++i) { DecalAge[i] += Dt; DecalM[i]->SetScalarParameterValue("Opacity", FMath::Clamp((26 - DecalAge[i]) / 6, 0.f, 1.f)); if (DecalAge[i] < 4) DecalM[i]->SetScalarParameterValue("Hot", DecalM[i]->K2_GetScalarParameterValue("Hot") * FMath::Exp(-Dt * 1.6f)); }
	for (int32 i = 0; i < Lights.Num(); ++i) if (Lights[i]->IsVisible()) { LightT[i].X -= Dt; Lights[i]->SetIntensity(LightT[i].Z * FMath::Square(FMath::Max(0.0, LightT[i].X / LightT[i].Y))); if (LightT[i].X <= 0) Lights[i]->SetVisibility(false); }
}

#define POOL ATMFX* F = ATMFX::Get(O); if (!F) return
void ATMFX::Blow(const UObject* O, const FVector& P, const FVector& D, int32 H, bool bFlesh)
{
	POOL; const float S = 1 + .55f * H; F->Flash(P - D * 30, FLinearColor(1, .62f, .28f), 16 * S * S, 600 * S, .12f); F->Puff(P, D * 40, .09f, 26 * S, 78 * S, .8f, FLinearColor(1, .66f, .34f), 3.2f * S);
	for (int32 i = 0; i < 16 * S; ++i) F->Streak(P, ((D * .9f + FMath::VRand()).GetSafeNormal() * Rn(300, 1250) + FVector(0, 0, 160)) * FMath::Sqrt(S), Rn(.18f, .55f), Rn(1.4f, 3.2f), FLinearColor(1, Rn(.42f, .68f), .16f), 900, .026f);
	for (int32 i = 0; i < 5 * S; ++i) F->Puff(P + FMath::VRand() * 14, D * Rn(60, 260) + FMath::VRand() * 90, Rn(.35f, .8f), 14, Rn(60, 120) * S, .34f, bFlesh ? FLinearColor(.10f, .035f, .025f) : FLinearColor(.32f, .28f, .23f), 0, 60);
	if (bFlesh) for (int32 i = 0; i < 7 * S; ++i) F->Puff(P, (D + FMath::VRand() * .7f) * Rn(180, 560) + FVector(0, 0, Rn(40, 260)), Rn(.3f, .65f), 5, Rn(9, 22), .85f, FLinearColor(.09f, .008f, .006f), 0, 980, .4f);
}
void ATMFX::Dust(const UObject* O, const FVector& P, float S) { POOL; for (int32 i = 0; i < 6; ++i) { const float a = Rn(0, 6.28f); F->Puff(P + FVector(0, 0, 8), FVector(FMath::Cos(a), FMath::Sin(a), .22f) * Rn(120, 330) * S, Rn(.6f, 1.3f), 22 * S, Rn(90, 170) * S, .20f, FLinearColor(.30f, .26f, .21f), 0, -12, 2.4f); } }
void ATMFX::Step(const UObject* O, const FVector& P, float S) { POOL; F->Puff(P + FVector(0, 0, 5), FVector(Rn(-30, 30), Rn(-30, 30), 26), Rn(.5f, .9f), 10 * S, Rn(38, 62) * S, .13f, FLinearColor(.30f, .26f, .21f)); }
void ATMFX::Slam(const UObject* O, const FVector& P0, float S, bool bGold)
{
	POOL; FVector P = P0; P.Z = ATMWorld::Ground(O, P0); const FLinearColor C = bGold ? FLinearColor(1, .62f, .20f) : FLinearColor(.85f, .74f, .58f); F->Ring(P, 460 * S, .60f, .5f, C); F->Ring(P, 260 * S, .38f, .4f, C); F->Crack(P, 250 * S, bGold ? .30f : .05f); F->Flash(P + FVector(0, 0, 90), FLinearColor(1, .6f, .25f), 70 * S, 1500 * S, .30f);
	for (int32 i = 0; i < 26; ++i) { const float a = i / 26.f * 6.283f + Rn(-.1f, .1f); const FVector D(FMath::Cos(a), FMath::Sin(a), 0); F->Puff(P + D * 60 * S + FVector(0, 0, 14), D * Rn(420, 980) * S + FVector(0, 0, Rn(40, 200)), Rn(.9f, 1.9f), 45 * S, Rn(200, 340) * S, .34f, FLinearColor(.30f, .26f, .21f), 0, -10, 2.6f); }
	for (int32 i = 0; i < 9; ++i) F->Puff(P + FMath::VRand() * 50, FVector(Rn(-90, 90), Rn(-90, 90), Rn(280, 780)) * S, Rn(.8f, 1.6f), 40 * S, Rn(150, 260) * S, .40f, FLinearColor(.24f, .21f, .17f), 0, 380);
	for (int32 i = 0; i < 42; ++i) { const float a = Rn(0, 6.283f); F->Streak(P + FVector(0, 0, 12), FVector(FMath::Cos(a) * Rn(150, 900), FMath::Sin(a) * Rn(150, 900), Rn(350, 1300)) * FMath::Sqrt(S), Rn(.5f, 1.3f), Rn(1.6f, 4.f), bGold ? FLinearColor(1, .55f, .14f) : FLinearColor(1, .62f, .32f), 1500, .022f); }
}
void ATMFX::Spirit(const UObject* O, const FVector& P, float R, const FLinearColor& C, int32 N) { POOL; for (int32 i = 0; i < N; ++i) { const FVector D = FMath::VRand(); F->Streak(P + D * R, -D * R * 1.7f + FVector(0, 0, 60), Rn(.35f, .6f), 1.6f, C, -80, .06f); } }

float FTMAudio::Master = 1;
USoundWave* FTMAudio::Wave(FName N) { static TMap<FName, TWeakObjectPtr<USoundWave>> M; if (TWeakObjectPtr<USoundWave>* F = M.Find(N)) if (F->IsValid()) return F->Get(); USoundWave* W = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Tianming/Audio/%s.%s"), *N.ToString(), *N.ToString()), nullptr, LOAD_NoWarn | LOAD_Quiet); if (W) { W->AddToRoot(); W->bLooping = N.ToString().Contains(TEXT("_Loop")); } M.Add(N, W); return W; }
static USoundAttenuation* Att(float R) { static TMap<int32, USoundAttenuation*> M; const int32 K = FMath::RoundToInt(R / 500); if (USoundAttenuation** F = M.Find(K)) return *F; USoundAttenuation* A = NewObject<USoundAttenuation>(); A->AddToRoot(); FSoundAttenuationSettings& S = A->Attenuation; S.bAttenuate = S.bSpatialize = true; S.AttenuationShape = EAttenuationShape::Sphere; S.AttenuationShapeExtents = FVector(R * .12f, 0, 0); S.FalloffDistance = R; S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound; S.dBAttenuationAtMax = -42; M.Add(K, A); return A; }
void FTMAudio::At(const UObject* O, FName N, const FVector& P, float V, float Pi, float R) { if (USoundWave* W = Wave(N)) UGameplayStatics::PlaySoundAtLocation(O, W, P, V * Master, Pi * FMath::FRandRange(.95f, 1.05f), 0, Att(R)); }
void FTMAudio::UI(const UObject* O, FName N, float V, float P) { if (USoundWave* W = Wave(N)) UGameplayStatics::PlaySound2D(O, W, V * Master, P); }
UAudioComponent* FTMAudio::Loop2D(const UObject* O, FName N, float V) { USoundWave* W = Wave(N); UAudioComponent* C = W ? UGameplayStatics::SpawnSound2D(O, W, FMath::Max(V, .001f), 1, 0, nullptr, false, false) : nullptr; if (C) C->bIsUISound = true; return C; }
USoundAttenuation* FTMAudio::Atten(float R) { return Att(R); }
