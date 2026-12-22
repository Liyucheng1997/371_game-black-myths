#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "TMAnim.h"
#include "TMFighter.generated.h"

class UProceduralMeshComponent; class ATMFighter;

/** Everything a combatant needs that comes from moves.json: mesh, scale, clips, moves, weapon bones. */
struct FTMKit { FString Mesh; float Scale = 1, Yaw = -90, Z = 0; TMap<FName, FTMMove> Moves; FName TipBone, BaseBone, HeadBone; FVector TipOff = FVector::ZeroVector, BaseOff = FVector::ZeroVector; FName Tip2; FVector Tip2Off = FVector::ZeroVector, Base2Off = FVector::ZeroVector; TArray<FTMChain> Chains; TMap<FName, FString> Clips, Fx; TMap<FName, TArray<FString>> Voice; TArray<FString> Mats; FString Weapon; FName WeaponBone; };

UCLASS(Abstract)
class TIANMING_API ATMFighter : public ACharacter
{
	GENERATED_BODY()
public:
	ATMFighter(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	bool LoadKit(const FString& Key);
	FTMKit Kit; UTMAnim* An() const; UPROPERTY() TArray<TObjectPtr<UObject>> Keep; UPROPERTY() TObjectPtr<UStaticMeshComponent> Weapon;
	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Trail; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> TrailM;
	float HP = 100, MaxHP = 100, Stop = 0, Frozen = 0, Radius = 45; bool bDead = false, bInvul = false, bHyper = false; float Facing = 0, FaceRate = 720, FaceWant = 0; TWeakObjectPtr<ATMFighter> Foe;
	bool Do(FName Move, float At = -1); bool Has(FName Move) const { const FTMMove* M = Kit.Moves.Find(Move); return M && M->Seq.IsValid(); } FName Cur() const { return An() && An()->Move ? An()->Move->Name : NAME_None; } bool CanCancel() const { return !An()->Move || An()->T >= An()->Move->Cancel; }
	virtual void TakeBlow(ATMFighter* By, const FTMHit& H, const FVector& At, const FVector& Dir) {} virtual void OnLand(ATMFighter* On, const FTMHit& H, const FVector& At) {} virtual void Cue(const FTMCue& C); virtual float DmgScale() const { return 1; }
	FVector Point(FName Bone) const; FVector Head() const; void HitStop(float T); float TrailOn = 0; FLinearColor TrailC = FLinearColor(.75f, .72f, .66f); float TrailP = 1; void Ghost(const FLinearColor& C, float Life);
	float DistTo(const AActor* A) const { return A ? FVector::Dist2D(GetActorLocation(), A->GetActorLocation()) : 1e6f; } float YawTo(const FVector& P) const { return (P - GetActorLocation()).Rotation().Yaw; } float Off(const FVector& P) const { return FMath::FindDeltaAngleDegrees(Facing, YawTo(P)); }
	void PlayFx(const FString& N, const FVector& P, const FRotator& R, float S = 1); float FootT = 0, Hop = 0; void Say(FName N, float V = 1, float Pitch = 1); float VoiceP = 1;
protected:
	TSet<int32> Struck; struct FTrailPt { FVector A, B; float Age; }; struct FTrailLine { TArray<FTrailPt> TP; FVector A = FVector::ZeroVector, B = FVector::ZeroVector, A2 = FVector::ZeroVector, B2 = FVector::ZeroVector; }; FTrailLine Line[2]; int32 FootDown = 0; bool FootWas[2] = { true, true };
	struct FGhost { TWeakObjectPtr<class UPoseableMeshComponent> C; TWeakObjectPtr<UMaterialInstanceDynamic> M; float Age = 0, Life = 1; }; TArray<FGhost> Ghosts;
	void Combat(); void Feet(float Dt); void DrawTrail(float Dt); void Lunging(float Dt); virtual void OnFoot(const FVector& P);
};
