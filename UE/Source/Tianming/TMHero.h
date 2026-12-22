#pragma once
#include "CoreMinimal.h"
#include "TMFighter.h"
#include "TMHero.generated.h"

/** The Destined One: light chain, three-stage smash, dodge with a perfect window, immobilise spell, hair clones, gourd. */
UCLASS()
class TIANMING_API ATMHero : public ATMFighter
{
	GENERATED_BODY()
public:
	ATMHero(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	virtual void TakeBlow(ATMFighter* By, const FTMHit& H, const FVector& At, const FVector& Dir) override; virtual void OnLand(ATMFighter* On, const FTMHit& H, const FVector& At) override; virtual float DmgScale() const override; virtual void Cue(const FTMCue& C) override;
	// input from the controller
	FVector2D Stick = FVector2D::ZeroVector; float CamYaw = 0; bool bSprint = false, bHeavyHeld = false, bLock = true, bControl = true, bStroll = false;
	void Light(); void HeavyDown(); void HeavyUp(); void Dodge(); void Spell(); void Clones(); void Drink(); void JumpNow();
	float Stam = 100, Mana = 100, Focus = 0; int32 Gourd = 4, Combo = 0, ChargeLv = 0; float ComboT = 0, SpellCd = 0, CloneCd = 0, StamT = 0, Charge = 0, IFrame = 0, DodgeT = 9, SlowT = 0, HurtT = 0, HealLeft = 0, GetUpT = 0; bool bCharging = false, bPerfect = false; FName Queued; float QueuedT = 0;
	UPROPERTY() TArray<TObjectPtr<class ATMClone>> Shades;
private:
	void Act(FName N); bool Busy() const; void Aim(float Rate); FVector WishDir() const; bool Pay(float S);
};

/** A hair clone: same mesh in a golden veil, runs a few moves at the enemy and bursts. */
UCLASS()
class TIANMING_API ATMClone : public ATMFighter
{
	GENERATED_BODY()
public:
	virtual void BeginPlay() override; virtual void Tick(float Dt) override; virtual void OnLand(ATMFighter* On, const FTMHit& H, const FVector& At) override; virtual float DmgScale() const override { return .35f; }
	float Life = 6.5f, Wait = 0; int32 Step = 0; TWeakObjectPtr<ATMHero> Master;
};
