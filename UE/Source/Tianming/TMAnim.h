#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "TMAnim.generated.h"

class UAnimSequence;

struct FTMLayer { const UAnimSequence* Seq = nullptr; float Time = 0, Weight = 0; bool bLoop = true; };
struct FTMAnimInput
{
	TArray<FTMLayer, TInlineAllocator<8>> Base;      // cycle blend, weights sum to one
	FTMLayer Act[2];                                 // [1] the move being left, [0] the current one
	float Upper = 0;                                 // 1 = Act[0] only drives the spine and arms
	FVector Flinch = FVector::ZeroVector;            // component space axis * degrees, spread along the spine
	FVector2D Look = FVector2D::ZeroVector;          // yaw, pitch of the head
	float LeanRoll = 0, LeanPitch = 0;
	float FootL = 0, FootR = 0, Pelvis = 0;          // ground offsets in cm
	FTransform ToWorld; float Dt = 0; FVector Wind = FVector::ZeroVector; bool bReset = false;
};
struct FTMChain { TArray<FName> Bones; float Stiff = .12f, Damp = .90f, Grav = 1.f; TArray<FVector> P, Q; };

struct FTMAnimProxy : public FAnimInstanceProxy
{
	FTMAnimProxy() {}
	FTMAnimProxy(UAnimInstance* I) : FAnimInstanceProxy(I) {}
	virtual void PreUpdate(UAnimInstance* I, float Dt) override;
	virtual bool Evaluate(FPoseContext& Out) override;
	FTMAnimInput In; TArray<FTMChain> Chains; bool bChainsSet = false;
};

/** One playable move, read from Content/Tianming/Data/moves.json. Times are seconds of the source clip. */
struct FTMHit { float T0 = 0, T1 = 0, Dmg = 10, Poise = 10, Reach = 220, Radius = 90, Yaw = 0, Arc = 70; int32 Heavy = 0; bool bAoe = false; };
struct FTMCue { float T = 0; FString What; FName Bone; float V = 1; };
struct FTMMove
{
	FName Name; TWeakObjectPtr<UAnimSequence> Seq; float From = 0, To = 0, Rate = 1, BlendIn = .10f, BlendOut = .22f, Cancel = 0, Turn = 0; bool bRoot = false, bSuper = false; float RootScale = 1;
	FName Then; const FTMMove* Next = nullptr; bool bAdd = false, bHold = false; TArray<FVector> Arc; TArray<FTMHit> Hits; TArray<FTMCue> Cues; TArray<FVector> Lunge; TArray<FVector2D> Speed;    // Lunge: t0, t1, cm ; Speed: from time t play at rate r
	float RateAt(float T) const { float R = Rate; for (const FVector2D& S : Speed) if (T >= S.X) R = S.Y; return R; }
};

UCLASS()
class TIANMING_API UTMAnim : public UAnimInstance
{
	GENERATED_BODY()
public:
	FTMAnimInput In;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FTMAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* P) override { delete P; }
	virtual void NativeUpdateAnimation(float Dt) override;

	// cycle: clips by name (Idle, IdleB, WalkF.., JogF, JogB, JogL, JogR, Sprint, Fall)
	TMap<FName, TWeakObjectPtr<UAnimSequence>> Clips; TMap<FName, float> ClipSpeed; TArray<FTMChain> ChainDefs;
	const UAnimSequence* Clip(FName N) const { const TWeakObjectPtr<UAnimSequence>* P = Clips.Find(N); return P ? P->Get() : nullptr; }
	FVector Vel = FVector::ZeroVector; float Yaw = 0; bool bAir = false, bCombat = false; float WantLookYaw = 0, WantLookPitch = 0;

	void Play(const FTMMove* M, float At = -1);
	void Stop(float Out = .2f);
	const FTMMove* Move = nullptr; float T = 0, PrevT = 0;
	bool Done() const { return !Move; }
	FVector TakeRoot() { const FVector R = Root; Root = FVector::ZeroVector; return R; }
	void Hurt(const FVector& WorldDir, float Deg);
	float FootTarget[2] = { 0, 0 };
	bool bTeleported = false;
private:
	float Phase = 0, Mv = 0, Run = 0, Spr = 0, Air = 0, IdleT = 0, AirT = 0, ActW = 0, OldW = 0, OldT = 0, OldRate = 1, OutT = .2f, Cmb = 0, LastYaw = 0; FVector2D Dir = FVector2D(1, 0); const UAnimSequence* Old = nullptr; FVector Root = FVector::ZeroVector, Fl = FVector::ZeroVector, FlV = FVector::ZeroVector;
};
