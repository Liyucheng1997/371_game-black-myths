#pragma once
#include "CoreMinimal.h"
#include "TMFighter.h"
#include "TMBoss.generated.h"

/** The demon king. Chooses strings by distance and bearing, breaks when its poise runs out, turns savage below half health. */
UCLASS()
class TIANMING_API ATMBoss : public ATMFighter
{
	GENERATED_BODY()
public:
	ATMBoss(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	virtual void TakeBlow(ATMFighter* By, const FTMHit& H, const FVector& At, const FVector& Dir) override; virtual void OnLand(ATMFighter* On, const FTMHit& H, const FVector& At) override; virtual float DmgScale() const override { return Phase == 2 ? 1.2f : 1.f; }
	void Seal(float T); void Wake(); bool bActive = false; int32 Phase = 1; float Poise = 100, MaxPoise = 100, PoiseT = 0, Think = 1.2f, Stagger = 0, SealT = 0, Strafe = 1, StrafeT = 0, FlinchCd = 0, DeadT = 0, Rate = 1; TArray<FName> Chain; FName Last; TMap<FName, float> Cd;
	struct FOption { FName Id; TArray<FName> Seq; float Min, Max, Arc, W, Cd; int32 Phase; }; TArray<FOption> Options;
protected:
	virtual void OnFoot(const FVector& P) override; void Choose(); void Next(); void Enrage();
};
