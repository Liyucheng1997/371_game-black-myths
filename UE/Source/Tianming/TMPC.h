#pragma once
#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "Widgets/SLeafWidget.h"
#include "TMPC.generated.h"

class ATMHero; class ATMBoss; class UAudioComponent;
enum class ETMState : uint8 { Title, Intro, Fight, Dead, Won };

/** Director of the demo: title, opening shots, camera, input, music, end cards. */
UCLASS()
class TIANMING_API ATMPC : public APlayerController
{
	GENERATED_BODY()
public:
	ATMPC(); virtual void BeginPlay() override; virtual void PlayerTick(float Dt) override; virtual void EndPlay(const EEndPlayReason::Type R) override; static ATMPC* Get(const UObject* O);
	UPROPERTY() TObjectPtr<ATMHero> Hero; UPROPERTY() TObjectPtr<ATMBoss> Boss; UPROPERTY() TObjectPtr<class ACameraActor> Cam; UPROPERTY() TObjectPtr<class UPointLightComponent> Fill; UPROPERTY() TObjectPtr<UPointLightComponent> Rim; UPROPERTY() TObjectPtr<UAudioComponent> Calm; UPROPERTY() TObjectPtr<UAudioComponent> War; UPROPERTY() TObjectPtr<UAudioComponent> Air;
	ETMState State = ETMState::Title; float ST = 0, Black = 1, BlackWant = 0, Bars = 1, ToastT = 0, CardT = 0, CardLen = 1, HudA = 0, HpLag = 1, BossLag = 1, EndT = 0, HitT = 0; FString ToastS, CardA, CardB; bool bLock = true, bPad = false, bPaused = false; int32 Tries = 0;
	void Toast(const FString& S) { ToastS = S; ToastT = 1.5f; } void Card(const FString& A, const FString& B, float L) { CardA = A; CardB = B; CardT = 0; CardLen = L; } void OnHeroDead(); void OnBossDead(); void OnPhase2(); void OnDamage(float D, const FVector& At, bool bBig);
	struct FDmg { FVector At; float V, Age; bool bBig; }; TArray<FDmg> Dmg;
private:
	TSharedPtr<class STMHud> Hud; FVector CP = FVector::ZeroVector, Piv = FVector::ZeroVector; FRotator CR = FRotator::ZeroRotator; float Yaw = 90, Pitch = -6, Dist = 430, Fov = 68, Mix = 0, SlowMo = 1; FVector MixP; FRotator MixR; float MixF = 60; int32 Shot = -1; float VolC = 0, VolW = 0;
	void Spawn(); void Go(ETMState S); void Input(float Dt); void Follow(float Dt); void Film(float Dt); void SetCam(const FVector& P, const FRotator& R, float F, float Focus = 0, float Fstop = 0); void Sound(float Dt); void Auto(float Dt);
	// scripted play for checking the build: -TMTest=fight|intro|moves|title  -TMRec=frames per second
	FString Test; float TestT = 0, AutoT = 0, NextPic = 0; int32 PicN = 0, Rec = 0, RecN = 0; float RecA = 0, RecB = 1e9; int32 MoveI = 0, LastH = 0; bool bAutoHold = false; float HoldT = 0;
};

class STMHud : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(STMHud) {} SLATE_ARGUMENT(TWeakObjectPtr<ATMPC>, PC) SLATE_END_ARGS()
	void Construct(const FArguments& A); virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); } virtual int32 OnPaint(const FPaintArgs& A, const FGeometry& G, const FSlateRect& C, FSlateWindowElementList& O, int32 L, const FWidgetStyle& S, bool bE) const override;
	TWeakObjectPtr<ATMPC> PC; FSlateBrush White; FString F1, F2;
};
