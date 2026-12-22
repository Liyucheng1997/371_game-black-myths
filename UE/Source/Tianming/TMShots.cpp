#include "TMShots.h"
#include "TMWorld.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

struct FShot { const TCHAR* Name; float Fov; float P[3]; float T[3]; };
/** generator frame, metres */
static const FShot Shots[] = {
	{ TEXT("arena"), 72, { 0, -19, 2.4f }, { 0, 20, 6.5f } }, { TEXT("low"), 60, { 3.5f, -12, .55f }, { -3, 14, 4.5f } }, { TEXT("buddha"), 50, { 6, -20, 2.0f }, { -52, 86, 38 } }, { TEXT("gate"), 66, { 2.5f, -50, -1.5f }, { -.5f, -20, 5 } },
	{ TEXT("side"), 66, { 17, -14, 2.2f }, { -14, 14, 4 } }, { TEXT("hall"), 62, { -9, 17.5f, 2.6f }, { 3, 28, 8 } }, { TEXT("wide"), 62, { 32, -58, 24 }, { -14, 44, 12 } }, { TEXT("floor"), 60, { 1.5f, -3, 1.1f }, { -1.5f, 3, 0 } }, { TEXT("west"), 66, { 12, 5, 2 }, { -20, 8, 5 } }, { TEXT("back"), 70, { 0, 13, 4.2f }, { 0, -20, 2.5f } } };

bool ATMShots::Requested(FString* Out) { FString S; const bool b = FParse::Value(FCommandLine::Get(), TEXT("TMShots="), S, false); if (Out) *Out = S; return b; }
ATMShots::ATMShots() { PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup = TG_PostUpdateWork; }
void ATMShots::BeginPlay()
{
	Super::BeginPlay(); FString S; Requested(&S); S.ParseIntoArray(Queue, TEXT(",")); if (Queue.Num() == 1 && Queue[0] == TEXT("all")) { Queue.Reset(); for (auto& Q : Shots) Queue.Add(Q.Name); }
	FParse::Value(FCommandLine::Get(), TEXT("TMWarm="), Warm); Cam = GetWorld()->SpawnActor<ACameraActor>(); Cam->GetCameraComponent()->bConstrainAspectRatio = false; Next();
}
void ATMShots::Place() {}
void ATMShots::Next()
{
	++Index; T = 0; bShot = false; FrameSum = 0; FrameN = 0; if (!Queue.IsValidIndex(Index)) { FGenericPlatformMisc::RequestExit(false); return; }
	for (const FShot& S : Shots) if (Queue[Index] == S.Name) { const FVector P = ATMWorld::W(S.P[0], S.P[1], S.P[2]), L = ATMWorld::W(S.T[0], S.T[1], S.T[2]); Cam->SetActorLocationAndRotation(P, (L - P).Rotation()); Cam->GetCameraComponent()->SetFieldOfView(S.Fov); }
}
void ATMShots::Tick(float Dt)
{
	Super::Tick(Dt); T += Dt; if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) if (PC->GetViewTarget() != Cam) PC->SetViewTarget(Cam);
	const float W = Index == 0 ? Warm + 10.f : Warm; if (T > W * .5f) { FrameSum += Dt; ++FrameN; }
	if (!bShot && T > W) { bShot = true; T = W; const FString F = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Shots") / (Queue[Index] + TEXT(".png"))); FScreenshotRequest::RequestScreenshot(F, true, false); UE_LOG(LogTemp, Display, TEXT("TM shot %s  %.1f ms"), *Queue[Index], FrameSum / FMath::Max(1, FrameN) * 1000.0); }
	if (bShot && T > W + 1.f) Next();
}
