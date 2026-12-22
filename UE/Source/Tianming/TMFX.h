#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TMFX.generated.h"

class UMaterialInstanceDynamic; class UStaticMeshComponent;

/** Pooled soft sprites, sparks, rings, decals and light flashes, plus the screen-level feedback values. */
UCLASS()
class TIANMING_API ATMFX : public AActor
{
	GENERATED_BODY()
public:
	ATMFX(); virtual void BeginPlay() override; virtual void Tick(float Dt) override; static ATMFX* Get(const UObject* O);
	struct FPuff { FVector P, V; float Age = 9, Life = 1, S0 = 10, S1 = 50, A = 1, Glow = 0, Grav = 0, Drag = 1.6f; };
	struct FStreak { FVector A, V; float Age = 9, Life = .1f, W = 1, Grav = 980, Len = .03f; };
	struct FRing { float Age = 9, Life = 1, S = 100, Op = 1; bool bSeal = false; TWeakObjectPtr<AActor> To; FVector Off; float Spin = 0; };
	TArray<FPuff> Puffs; TArray<FStreak> Streaks; TArray<FRing> Rings; int32 NP = 0, NS = 0, NR = 0, ND = 0, NL = 0;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> PuffC; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> PuffM;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> StreakC; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> StreakM;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> RingC; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> RingM; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> SealM;
	UPROPERTY() TArray<TObjectPtr<class UDecalComponent>> Decals; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> DecalM; TArray<float> DecalAge;
	UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> Lights; TArray<FVector> LightT;
	void Puff(const FVector& P, const FVector& V, float Life, float S0, float S1, float A, const FLinearColor& C, float Glow = 0, float Grav = 0, float Drag = 1.6f);
	void Streak(const FVector& A, const FVector& V, float Life, float W, const FLinearColor& C, float Grav = 980, float Len = .03f);
	void Ring(const FVector& P, float Size, float Life, float Op, const FLinearColor& C);
	void Seal(AActor* To, float Life); void SealOff();
	void Crack(const FVector& P, float Size, float Hot); void Flash(const FVector& P, const FLinearColor& C, float I, float R, float Life);

	static float Trauma; static float Punch; static float Hurt; static float Focus;          // camera shake 0..1, fov kick in degrees, red edge, gold edge
	static void Shake(float T) { Trauma = FMath::Min(1.f, FMath::Max(Trauma, T) + T * .15f); }
	static void Blow(const UObject* O, const FVector& P, const FVector& Dir, int32 Heavy, bool bFlesh);
	static void Slam(const UObject* O, const FVector& P, float S, bool bGold);
	static void Dust(const UObject* O, const FVector& P, float S); static void Step(const UObject* O, const FVector& P, float S);
	static void Spirit(const UObject* O, const FVector& P, float R, const FLinearColor& C, int32 N);
};

struct FTMAudio
{
	static float Master; static class USoundWave* Wave(FName N);
	static void At(const UObject* O, FName N, const FVector& P, float V = 1, float Pi = 1, float R = 6000); static void UI(const UObject* O, FName N, float V = 1, float Pi = 1);
	static class USoundAttenuation* Atten(float R); static class UAudioComponent* Loop2D(const UObject* O, FName N, float V);
};
