#include "TMBoss.h"
#include "TMFX.h"
#include "TMHero.h"
#include "TMPC.h"
#include "TMWorld.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"

ATMBoss::ATMBoss() { GetCapsuleComponent()->InitCapsuleSize(95, 130); Radius = 112; MaxHP = HP = 2400; GetCharacterMovement()->MaxAcceleration = 1500; }
void ATMBoss::BeginPlay()
{
	Super::BeginPlay(); LoadKit(TEXT("boss")); VoiceP = .82f; TrailC = FLinearColor(.55f, .42f, .36f); TrailP = .8f;
	Options = { // id, sequence, distance range from skin to skin, bearing, weight, cooldown, first phase
		{ "swipe", { "A1", "A2" }, 0, 230, 75, 3.f, 0, 1 }, { "string", { "A1", "A2", "A3" }, 0, 240, 65, 2.6f, 5, 1 }, { "slam", { "Slam" }, 0, 300, 70, 1.8f, 6, 1 }, { "spin", { "Spin" }, 0, 260, 180, 1.4f, 8, 1 }, { "leap", { "Leap" }, 380, 1100, 60, 3.f, 8, 1 }, { "charge", { "Rush", "A3" }, 420, 1400, 50, 2.6f, 9, 1 }, { "back", { "Spin" }, 0, 300, 180, .8f, 5, 1 },
		{ "fury", { "A1", "A2", "A3", "Slam" }, 0, 260, 70, 3.4f, 9, 2 }, { "quake", { "Leap", "Slam" }, 250, 1100, 60, 3.f, 10, 2 }, { "storm", { "Rush", "Spin", "A2" }, 300, 1400, 60, 2.6f, 11, 2 } };
}
void ATMBoss::Wake() { bActive = true; Think = .5f; }
void ATMBoss::OnFoot(const FVector& P) { ATMFX::Dust(this, P, .45f); FTMAudio::At(this, FMath::RandBool() ? "Stomp1" : "Stomp2", P, .55f, 1, 5000); if (Foe.IsValid()) ATMFX::Shake(FMath::Clamp(.17f - DistTo(Foe.Get()) / 7000, 0.f, .16f)); }
void ATMBoss::Seal(float T)
{
	if (Hop > 4 || Cur().ToString().StartsWith(TEXT("Leap"))) { Chain.Reset(); Do("Leap3", .30f); Hop = 0; GetMesh()->SetRelativeLocation(FVector(0, 0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() + Kit.Z)); }      // never leave it hanging in the air
	SealT = T; Frozen = T; if (ATMFX* F = ATMFX::Get(this)) F->Seal(this, T); ATMFX::Shake(.3f); }

void ATMBoss::Choose()
{
	ATMFighter* F = Foe.Get(); if (!F) return; const float D = DistTo(F) - Radius - F->Radius, B = FMath::Abs(Off(F->GetActorLocation())); float Sum = 0; TArray<TPair<const FOption*, float>> L; const float Now = GetWorld()->GetTimeSeconds();
	for (const FOption& O : Options) { if (O.Phase > Phase || D < O.Min || D > O.Max || B > O.Arc || (O.Id == "back" && B < 90) || (O.Id == "spin" && B > 150)) continue; const float* C = Cd.Find(O.Id); if (C && *C > Now) continue; bool bOk = true; for (FName N : O.Seq) bOk &= Has(N); if (!bOk) continue; const float W = O.W * (O.Id == Last ? .35f : 1.f); L.Add({ &O, W }); Sum += W; }
	if (!L.Num()) return; float R = FMath::FRand() * Sum; for (auto& P : L) { R -= P.Value; if (R <= 0) { Chain = P.Key->Seq; Last = P.Key->Id; Cd.Add(Last, Now + P.Key->Cd); Next(); return; } }
}
void ATMBoss::Next() { if (!Chain.Num()) return; const FName N = Chain[0]; Chain.RemoveAt(0); if (Foe.IsValid()) FaceWant = YawTo(Foe->GetActorLocation()); if (Foe.IsValid() && Foe->bDead) { Chain.Reset(); return; } Do(N); FaceRate = An()->Move && An()->Move->Turn > 0 ? An()->Move->Turn : 160;  }
void ATMBoss::Enrage() { Phase = 2; Chain.Reset(); Stagger = 0; bInvul = true; Do("Roar"); Think = .4f; Poise = MaxPoise = 130; if (ATMWorld* W = ATMWorld::Get(this)) W->SetPhase(1); if (ATMPC* P = ATMPC::Get(this)) P->OnPhase2(); }
void ATMBoss::OnLand(ATMFighter* On, const FTMHit& H, const FVector& At) {}
void ATMBoss::TakeBlow(ATMFighter* By, const FTMHit& H, const FVector& At, const FVector& Dir)
{
	if (bDead || bInvul || !bActive) return; const bool bWeak = Stagger > 0 || SealT > 0; const float D = H.Dmg * (bWeak ? 1.35f : 1.f); HP -= D; By->OnLand(this, H, At); if (FMath::FRand() < .16f) Say("Pain", .7f); ATMFX::Blow(this, At, Dir, H.Heavy, true); FTMAudio::At(this, H.Heavy ? "HitHeavy" : FName(*FString::Printf(TEXT("Hit%d"), FMath::RandRange(1, 3))), At, .95f); An()->Hurt(Dir, 7 + 9 * H.Heavy); if (ATMPC* P = ATMPC::Get(this)) P->OnDamage(D, At, H.Heavy > 0 || bWeak);
	PoiseT = 3.5f; if (!bWeak) Poise -= H.Poise; if (SealT > 0 && H.Heavy) { SealT = Frozen = FMath::Min(SealT, .05f); }
	if (HP <= 0) { HP = 0; bDead = true; Chain.Reset(); Frozen = SealT = 0; if (ATMFX* F = ATMFX::Get(this)) F->SealOff(); Do("Death"); Say("Death", 1.f); FTMAudio::At(this, "DeathRoar", Head(), .6f, 1, 12000); if (ATMPC* P = ATMPC::Get(this)) P->OnBossDead(); return; }
	if (Phase == 1 && HP < MaxHP * .52f && SealT <= 0) { Enrage(); return; }
	if (Poise <= 0 && !bWeak) { Poise = MaxPoise; Chain.Reset(); Stagger = 3.1f; Do("Stun"); GetCharacterMovement()->Velocity = Dir * 420; Say("PainHeavy"); FTMAudio::UI(this, "Clang", .5f); return; }
	if (FlinchCd <= 0 && SealT <= 0 && (H.Heavy || FMath::FRand() < .22f) && (!An()->Move || (!bHyper && An()->T > An()->Move->Cancel)) && Has("Hit")) { FlinchCd = 2.6f; Chain.Reset(); Do("Hit"); Say("Pain"); GetCharacterMovement()->Velocity = Dir * 260; }
}

void ATMBoss::Tick(float Dt)
{
	UTMAnim* A = An(); if (!A) { Super::Tick(Dt); return; } if (SealT > 0) { SealT -= Dt; if (SealT <= 0) { if (ATMFX* F = ATMFX::Get(this)) F->SealOff(); FTMAudio::At(this, "SealBreak", GetActorLocation(), .8f); if (Phase == 1 && HP < MaxHP * .52f && !bDead) Enrage(); } Super::Tick(Dt); return; }
	PoiseT -= Dt; FlinchCd -= Dt; Stagger -= Dt; if (PoiseT <= 0) Poise = FMath::Min(MaxPoise, Poise + Dt * 22); if (Stagger > 0 && !A->Move) Do("Stun"); if (Stagger <= 0 && Cur() == "Stun") A->Stop(.4f); if (bInvul && Cur() != "Roar" && bActive) bInvul = false; if (bDead) DeadT += Dt;
	if (bActive && !bDead && Foe.IsValid() && Stagger <= 0)
	{
		ATMFighter* F = Foe.Get(); const float D = DistTo(F) - Radius - F->Radius, B = Off(F->GetActorLocation()); A->WantLookYaw = FMath::Abs(B) < 100 ? B : 0; const FTMMove* M = A->Move;
		if (M) { bool bWind = M->Hits.Num() == 0; for (const FTMHit& H : M->Hits) if (A->T < H.T0 - .10f && (&H == &M->Hits[0] || M->Hits.Num() > 1)) bWind = true; if (bWind && Cur() != "Roar" && Cur() != "Hit") { FaceWant = YawTo(F->GetActorLocation()); FaceRate = M->Turn > 0 ? M->Turn : 170; } if (Chain.Num() && A->T >= M->Cancel) Next(); else if (!Chain.Num() && A->T >= M->To - .05f) Think = Phase == 2 ? FMath::FRandRange(.15f, .6f) : FMath::FRandRange(.45f, 1.25f); }
		else if (F->bDead) { FaceWant = YawTo(F->GetActorLocation()); FaceRate = 90; Chain.Reset(); if (D < 260) { GetCharacterMovement()->MaxWalkSpeed = 170; AddMovementInput(-FRotator(0, FaceWant, 0).Vector()); } }
		else
		{
			Think -= Dt; FaceWant = YawTo(F->GetActorLocation()); FaceRate = 200; if (Think <= 0) Choose();
			if (!A->Move) { StrafeT -= Dt; if (StrafeT <= 0) { StrafeT = FMath::FRandRange(1.f, 2.4f); Strafe = FMath::RandBool() ? 1 : -1; } const FVector To = FRotator(0, FaceWant, 0).Vector(), Sd(-To.Y, To.X, 0); const bool bFar = D > 320; GetCharacterMovement()->MaxWalkSpeed = bFar ? (Phase == 2 ? 560 : 430) : 170; AddMovementInput(bFar ? To : D < 90 ? (-To + Sd * Strafe * .6f).GetSafeNormal() : (Sd * Strafe + To * (D > 200 ? .5f : 0.f)).GetSafeNormal()); }
		}
	}
	Super::Tick(Dt);
}
