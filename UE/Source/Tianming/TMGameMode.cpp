#include "TMGameMode.h"
#include "TMFX.h"
#include "TMPC.h"
#include "TMShots.h"
#include "TMWorld.h"
#include "Engine/World.h"
void ATMGameMode::InitGame(const FString& M, const FString& O, FString& E) { Super::InitGame(M, O, E); PlayerControllerClass = ATMPC::StaticClass(); DefaultPawnClass = nullptr; HUDClass = nullptr; bStartPlayersAsSpectators = false; GetWorld()->SpawnActor<ATMWorld>(); GetWorld()->SpawnActor<ATMFX>(); }
void ATMGameMode::StartPlay() { Super::StartPlay(); if (ATMShots::Requested()) GetWorld()->SpawnActor<ATMShots>(); }
