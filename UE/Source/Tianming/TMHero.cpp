#include "TMHero.h"
#include "TMBoss.h"
#include "TMFX.h"
#include "TMPC.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"

ATMHero::ATMHero() { GetCapsuleComponent()->InitCapsuleSize(38, 92); Radius = 38; MaxHP = HP = 320; }
void ATMHero::BeginPlay() { Super::BeginPlay(); LoadKit(TEXT("hero")); An()->bCombat = true; }

FVector ATMHero::WishDir() const { return Stick.SizeSquared() < .02 ? FVector::ZeroVector : FRotator(0, CamYaw, 0).RotateVector(FVector(Stick.Y, Stick.X, 0)).GetClampedToMaxSize(1); }
bool ATMHero::Pay(float S) { if (Stam <= 1) return false; Stam = FMath::Max(0.f, Stam - S); StamT = .75f; return true; }
bool ATMHero::Busy() const { return bDead || Frozen > 0 || !CanCancel(); }
void ATMHero::Aim(float Rate) { FaceRate = Rate; const FVector W = WishDir(); if (Foe.IsValid() && !Foe->bDead && (bLock || DistTo(Foe.Get()) < 650) && (W.IsNearlyZero() || bLock || FMath::Abs(FMath::FindDeltaAngleDegrees(W.Rotation().Yaw, YawTo(Foe->GetActorLocation()))) < 75)) FaceWant = YawTo(Foe->GetActorLocation()); else if (!W.IsNearlyZero()) FaceWant = W.Rotation().Yaw; }
void ATMHero::Act(FName N) { Aim(900); if (Do(N)) { const FTMMove& M = Kit.Moves[N]; if (M.Turn > 0) FaceRate = M.Turn; } }

void ATMHero::Light()
{
	if (!bControl || bDead) return; if (Busy() || bCharging) { Queued = "Light"; QueuedT = .38f; return; } if (!Pay(9)) return;
	if (GetCharacterMovement()->IsFalling() && Has("AirLight")) { Act("AirLight"); return; } if (bSprint && GetVelocity().Size2D() > 480 && Has("SprintHit") && Combo == 0) { Act("SprintHit"); ComboT = .8f; Combo = 1; return; }
	static const FName L[5] = { "Light1", "Light2", "Light3", "Light4", "Light5" }; if (ComboT <= 0) Combo = 0; int32 i = Combo; while (i > 0 && !Has(L[i % 5])) i = 0; Act(L[i]); Combo = (i + 1) % 5; ComboT = 1.5f;
}
void ATMHero::HeavyDown() { if (!bControl || bDead) return; bHeavyHeld = true; if (Busy()) { Queued = "Heavy"; QueuedT = .38f; return; } if (Stam < 6) return; bCharging = true; Charge = 0; ChargeLv = 0; Act("Charge"); FTMAudio::At(this, "Swing1", GetActorLocation(), .4f, .8f); }
void ATMHero::HeavyUp()
{
	bHeavyHeld = false; if (Queued == "Heavy") { Queued = "Quick"; return; } if (!bCharging) return; bCharging = false; const int32 Full = FMath::FloorToInt(Focus); ChargeLv = FMath::Min(Full, 3); if (!Pay(16)) { An()->Stop(); return; }
	Focus -= ChargeLv; Act(ChargeLv >= 3 ? "Smash3" : ChargeLv == 2 ? "Smash2" : "Smash1"); if (ChargeLv > 0) { TrailC = FLinearColor(1, .60f, .20f); TrailP = 1.6f + ChargeLv * .5f; } bHyper = true;
}
void ATMHero::Dodge()
{
	if (!bControl || bDead || Frozen > 0 || GetCharacterMovement()->IsFalling()) return; if (An()->Move && !CanCancel() && !(An()->T < An()->Move->From + .16f * An()->Move->Rate) && HurtT > 0) return; if (DodgeT < .30f) { Queued = "Dodge"; QueuedT = .25f; return; } if (!Pay(17)) return; bCharging = false; Combo = 0; Queued = NAME_None;
	FVector W = WishDir(); if (W.IsNearlyZero()) W = -FRotator(0, Facing, 0).Vector(); W.Normalize(); FName N = "DodgeF"; if (bLock && Foe.IsValid() && Has("DodgeB")) { FaceWant = Facing = YawTo(Foe->GetActorLocation()); const float D = FMath::FindDeltaAngleDegrees(Facing, W.Rotation().Yaw); N = FMath::Abs(D) < 45 ? "DodgeF" : FMath::Abs(D) > 135 ? "DodgeB" : D > 0 ? "DodgeR" : "DodgeL"; if (!Has(N)) { N = "DodgeF"; Facing = FaceWant = W.Rotation().Yaw; } } else Facing = FaceWant = W.Rotation().Yaw;
	Do(N); DodgeT = 0; IFrame = .36f; GetCharacterMovement()->Velocity = W * 1150; FTMAudio::At(this, "Dodge", GetActorLocation(), .7f); ATMFX::Dust(this, GetActorLocation() - FVector(0, 0, 90), .7f); Ghost(FLinearColor(.75f, .82f, .95f), .28f);
}
void ATMHero::JumpNow() { if (bControl && !Busy() && Pay(8)) { bCharging = false; Jump(); if (Has("Jump")) Do("Jump"); FTMAudio::At(this, "Dodge", GetActorLocation(), .4f, 1.3f); } }
void ATMHero::Spell()
{
	if (!bControl || Busy() || SpellCd > 0 || Mana < 30) return; Mana -= 30; SpellCd = 22; Act(Has("Spell") ? "Spell" : "Light1"); FTMAudio::UI(this, "Seal", .8f); if (ATMBoss* B = Cast<ATMBoss>(Foe.Get())) if (!B->bDead && !B->bInvul && DistTo(B) < 1500) { B->Seal(4.2f); if (ATMPC* P = ATMPC::Get(this)) P->Toast(TEXT("定")); }
}
void ATMHero::Clones()
{
	if (!bControl || Busy() || CloneCd > 0 || Mana < 45) return; Mana -= 45; CloneCd = 45; Act(Has("CloneCast") ? "CloneCast" : Has("Spell") ? "Spell" : "Light1"); FTMAudio::UI(this, "Seal", .7f, 1.3f); if (ATMPC* P = ATMPC::Get(this)) P->Toast(TEXT("身外身"));
	for (int32 i = 0; i < 4; ++i) { const float a = Facing + 90 + (i - 1.5f) * 52 + 90; const FVector L = GetActorLocation() + FRotator(0, a, 0).Vector() * 190 + FVector(0, 0, 10); FActorSpawnParameters S; S.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn; if (ATMClone* C = GetWorld()->SpawnActor<ATMClone>(L, FRotator(0, Facing, 0), S)) { C->Master = this; C->Foe = Foe; C->Wait = .25f + i * .28f; Shades.Add(C); PlayFx("CloneIn", L - FVector(0, 0, 90), FRotator(0, Facing, 0)); ATMFX::Spirit(this, L, 120, FLinearColor(1, .7f, .3f), 24); } }
}
void ATMHero::Drink() { if (!bControl || Busy() || Gourd <= 0 || GetCharacterMovement()->IsFalling()) return; --Gourd; HealLeft = MaxHP * .42f; if (Has("Drink")) Do("Drink"); An()->In.Upper = 1; FTMAudio::At(this, "Drink", GetActorLocation(), .8f); }
float ATMHero::DmgScale() const { return 1.f + .22f * ChargeLv * Cur().ToString().StartsWith(TEXT("Smash")) + (SlowT > 0 ? .25f : 0.f); }
void ATMHero::Cue(const FTMCue& C)
{
	if ((C.What == TEXT("slam") || C.What == TEXT("gold")) && Cur().ToString().StartsWith(TEXT("Smash"))) { FTMCue X = C; X.V *= .7f + .32f * ChargeLv; X.What = ChargeLv > 0 ? TEXT("gold") : TEXT("slam"); ATMFighter::Cue(X); return; } ATMFighter::Cue(C);
}
void ATMHero::OnLand(ATMFighter* On, const FTMHit& H, const FVector& At)
{
	const int32 Hv = H.Heavy + (ChargeLv > 1 ? 1 : 0); HitStop(.055f + .045f * Hv); On->HitStop(.065f + .05f * Hv); ATMFX::Shake(.24f + .22f * Hv); if (Hv > 0) PlayFx("HitFire", At, (At - GetActorLocation()).Rotation(), 1.f); else PlayFx("Hit", At, (At - GetActorLocation()).Rotation(), 1.f); ATMFX::Punch = FMath::Max(ATMFX::Punch, 1.2f + 2.4f * Hv); if (Hv == 0) Focus = FMath::Min(4.f, Focus + .24f); Mana = FMath::Min(100.f, Mana + 2.5f);
}
void ATMHero::TakeBlow(ATMFighter* By, const FTMHit& H, const FVector& At, const FVector& Dir)
{
	if (bDead || bInvul) return; ATMPC* PC = ATMPC::Get(this); if (IFrame > 0)
	{
		if (!bPerfect && DodgeT < .24f) { bPerfect = true; SlowT = .62f; Focus = FMath::Min(4.f, Focus + 1); Stam = FMath::Min(100.f, Stam + 25); FTMAudio::UI(this, "Perfect", .75f); ATMFX::Focus = 1; Ghost(FLinearColor(1, .66f, .25f), .9f); if (PC) PC->Toast(TEXT("识破")); } return;
	}
	float D = H.Dmg; if (bHyper) D *= .6f; static const bool bEasy = FParse::Param(FCommandLine::Get(), TEXT("TMEasy")); if (bEasy) D *= .3f; HP -= D; ATMFX::Hurt = FMath::Min(1.f, .45f + D / 90); ATMFX::Shake(.35f + .2f * H.Heavy); HitStop(.05f + .04f * H.Heavy); By->HitStop(.05f + .03f * H.Heavy); ATMFX::Blow(this, At, Dir, H.Heavy, true); Say(H.Heavy > 1 ? "PainHeavy" : "Pain", .9f); FTMAudio::At(this, H.Heavy ? "HitHeavy" : FName(*FString::Printf(TEXT("Hit%d"), FMath::RandRange(1, 3))), At, .9f); An()->Hurt(Dir, 16); HealLeft = 0;
	if (HP <= 0) { HP = 0; bDead = true; bCharging = false; Do("Death"); Say("Death"); if (PC) PC->OnHeroDead(); return; } if (bHyper && H.Heavy < 2) return;
	bCharging = false; Combo = 0; Queued = NAME_None; const float Ya = FMath::FindDeltaAngleDegrees(Facing, (-Dir).Rotation().Yaw); FName N = H.Heavy >= 2 && Has("Knock") ? "Knock" : FMath::Abs(Ya) < 60 ? "HitF" : FMath::Abs(Ya) > 125 ? "HitB" : Ya > 0 ? "HitR" : "HitL"; if (!Has(N)) N = "HitF"; if (N == "Knock") Facing = FaceWant = (-Dir).Rotation().Yaw; Do(N); HurtT = .45f; IFrame = N == "Knock" ? 1.3f : .0f; GetCharacterMovement()->Velocity = Dir * (H.Heavy >= 2 ? 1250 : H.Heavy ? 760 : 360);
}

void ATMHero::Tick(float Dt)
{
	const float Rd = FApp::GetDeltaTime(); SlowT -= Rd; HurtT -= Dt; ComboT -= Dt; SpellCd -= Dt; CloneCd -= Dt; IFrame -= Dt; DodgeT += Dt; QueuedT -= Dt; StamT -= Dt; if (DodgeT > .5f) bPerfect = false; if (StamT <= 0 && !bCharging) Stam = FMath::Min(100.f, Stam + Dt * 38); Mana = FMath::Min(100.f, Mana + Dt * 1.2f); if (HealLeft > 0) { const float H = FMath::Min(HealLeft, Dt * MaxHP * .42f / 1.1f); HealLeft -= H; HP = FMath::Min(MaxHP, HP + H); }
	UTMAnim* A = An(); if (!A) { Super::Tick(Dt); return; } UCharacterMovementComponent* M = GetCharacterMovement(); if (!Cur().ToString().StartsWith(TEXT("Smash"))) { ChargeLv = 0; TrailC = FLinearColor(.80f, .76f, .68f); TrailP = 1; }
	if (QueuedT > 0 && !Queued.IsNone() && !Busy() && !bCharging) { const FName Q = Queued; Queued = NAME_None; if (Q == "Light") Light(); else if (Q == "Dodge") Dodge(); else if (Q == "Heavy") HeavyDown(); else if (Q == "Quick") { HeavyDown(); HeavyUp(); } }
	if (bCharging) { if (Cur() != "Charge") bCharging = false; else { Charge += Dt; const int32 L0 = FMath::FloorToInt(Focus); if (Stam > 0) { Focus = FMath::Min(4.f, Focus + Dt * .85f); Stam = FMath::Max(0.f, Stam - Dt * 7); } if (FMath::FloorToInt(Focus) > L0) { FTMAudio::UI(this, "ChargeUp", .6f, 1.f + .12f * Focus); const FVector Tp = GetMesh()->GetSocketTransform(Kit.TipBone).TransformPosition(Kit.TipOff); if (ATMFX* F = ATMFX::Get(this)) { F->Flash(Tp, FLinearColor(1, .6f, .2f), 240, 900, .4f); F->Puff(Tp, FVector::ZeroVector, .3f, 30, 190, 1, FLinearColor(1, .62f, .2f), 10); } ATMFX::Shake(.18f); } ATMFX::Spirit(this, GetMesh()->GetSocketTransform(Kit.TipBone).TransformPosition(Kit.TipOff), 90, FLinearColor(1, .62f, .22f), FMath::FRand() < Dt * 30 ? 2 : 0); const FTMMove* Mo = A->Move; if (A->T > Mo->To - .05f) A->T = A->PrevT = FMath::Max(Mo->Cancel, Mo->To - .06f); Aim(300); } }
	const FVector W = bControl && !bDead ? WishDir() : FVector::ZeroVector; const bool bMoveFree = !A->Move || CanCancel() || A->In.Upper > .5f; const bool bRunning = bSprint && Stam > 0 && !W.IsNearlyZero() && bMoveFree && !bCharging; if (bRunning && GetVelocity().Size2D() > 300) { Stam = FMath::Max(0.f, Stam - Dt * 9); StamT = .4f; }
	M->MaxWalkSpeed = A->In.Upper > .5f ? 190 : bRunning ? 700 : 470; if (bCharging) M->MaxWalkSpeed = 120; if (bStroll) M->MaxWalkSpeed = 165; A->bCombat = !bStroll;
	if (bMoveFree && !W.IsNearlyZero() && Frozen <= 0) { if (A->Move && CanCancel() && A->In.Upper < .5f && !bCharging && A->T > A->Move->Cancel + .03f) A->Stop(.22f); AddMovementInput(W); if (bLock && Foe.IsValid() && !Foe->bDead && !bRunning) { FaceWant = YawTo(Foe->GetActorLocation()); FaceRate = 620; } else { FaceWant = W.Rotation().Yaw; FaceRate = 720; } } else if (bCharging && !W.IsNearlyZero()) AddMovementInput(W);
	if (Foe.IsValid() && !Foe->bDead) { A->WantLookYaw = Off(Foe->GetActorLocation()); if (FMath::Abs(A->WantLookYaw) > 100) A->WantLookYaw = 0; A->WantLookPitch = FMath::RadiansToDegrees(FMath::Atan2(Foe->Head().Z - Head().Z, FMath::Max(DistTo(Foe.Get()), 80.f))); } else A->WantLookYaw = A->WantLookPitch = 0;
	Super::Tick(Dt);
}

// ------------------------------------------------------------------------------------------------ clones
void ATMClone::BeginPlay()
{
	Super::BeginPlay(); GetCapsuleComponent()->InitCapsuleSize(34, 92); GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore); LoadKit(TEXT("hero")); bInvul = true; if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tianming/Materials/M_Veil.M_Veil"))) GetMesh()->SetOverlayMaterial(M); TrailC = FLinearColor(1, .62f, .22f); TrailP = 1.5f;
}
void ATMClone::OnLand(ATMFighter* On, const FTMHit& H, const FVector& At) { HitStop(.04f); ATMFX::Shake(.10f); }
void ATMClone::Tick(float Dt)
{
	Life -= Dt; Wait -= Dt; if (Life <= 0 || !Foe.IsValid() || Foe->bDead) { PlayFx("CloneOut", GetActorLocation(), FRotator::ZeroRotator); ATMFX::Spirit(this, GetActorLocation(), 60, FLinearColor(1, .7f, .3f), 30); if (ATMFX* F = ATMFX::Get(this)) for (int32 i = 0; i < 10; ++i) F->Puff(GetActorLocation() + FMath::VRand() * 50, FMath::VRand() * 90 + FVector(0, 0, 60), FMath::FRandRange(.5f, 1.1f), 30, 130, .35f, FLinearColor(.8f, .68f, .5f), 1); Destroy(); return; }
	if (An() && Wait <= 0 && !An()->Move) { const float D = DistTo(Foe.Get()) - Foe->Radius; FaceWant = YawTo(Foe->GetActorLocation()); FaceRate = 900; if (D > 170) { GetCharacterMovement()->MaxWalkSpeed = 720; AddMovementInput(FRotator(0, FaceWant, 0).Vector()); } else { static const FName L[4] = { "Light1", "Light3", "Light2", "Smash1" }; Do(L[(Step++ + GetUniqueID()) % 4]); Wait = .1f; } }
	Super::Tick(Dt);
}
