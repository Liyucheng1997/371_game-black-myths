#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "TMGameMode.generated.h"
UCLASS()
class TIANMING_API ATMGameMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	virtual void InitGame(const FString& M, const FString& O, FString& E) override;
	virtual void StartPlay() override;
};
