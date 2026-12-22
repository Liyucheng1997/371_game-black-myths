#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TMShots.generated.h"

/** Fixed cameras used to compare the picture between versions: -TMShots=bay,street,... writes Saved/Shots/<name>.png and quits. */
UCLASS()
class TIANMING_API ATMShots : public AActor
{
	GENERATED_BODY()
public:
	ATMShots();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	static bool Requested(FString* Out = nullptr);
	UPROPERTY() TObjectPtr<class ACameraActor> Cam;
	TArray<FString> Queue;
	int32 Index = -1; float T = 0; bool bShot = false; float Warm = 9.f; double FrameSum = 0; int32 FrameN = 0;
	void Next(); void Place();
};
