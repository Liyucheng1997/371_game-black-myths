#include "TMFighter.h"
#include "TMFX.h"
#include "TMWorld.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Particles/ParticleSystem.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

ATMFighter::ATMFighter()
{
	PrimaryActorTick.bCanEverTick = true; bUseControllerRotationYaw = false; AutoPossessAI = EAutoPossessAI::Disabled; UCharacterMovementComponent* M = GetCharacterMovement(); M->bOrientRotationToMovement = false; M->MaxAcceleration = 3200; M->BrakingDecelerationWalking = 2600; M->GroundFriction = 9; M->MaxStepHeight = 42; M->SetWalkableFloorAngle(50); M->bRunPhysicsWithNoController = true; M->AirControl = .25f; M->GravityScale = 1.5f; M->JumpZVelocity = 700;
	Trail = CreateDefaultSubobject<UProceduralMeshComponent>("Trail"); Trail->SetupAttachment(RootComponent); Trail->SetUsingAbsoluteLocation(true); Trail->SetUsingAbsoluteRotation(true); Trail->SetUsingAbsoluteScale(true); Trail->SetCollisionEnabled(ECollisionEnabled::NoCollision); Trail->SetCastShadow(false); Trail->bUseAsyncCooking = false; Weapon = CreateDefaultSubobject<UStaticMeshComponent>("Weapon"); Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision); Weapon->SetupAttachment(GetMesh());
}
UTMAnim* ATMFighter::An() const { return Cast<UTMAnim>(GetMesh()->GetAnimInstance()); }

static UObject* Asset(const FString& P) { if (P.IsEmpty()) return nullptr; FString N; P.Split(TEXT("/"), nullptr, &N, ESearchCase::IgnoreCase, ESearchDir::FromEnd); UObject* O = StaticLoadObject(UObject::StaticClass(), nullptr, *(P.Contains(TEXT(".")) ? P : P + TEXT(".") + N), nullptr, LOAD_NoWarn | LOAD_Quiet); if (!O) UE_LOG(LogTemp, Warning, TEXT("TM no asset %s"), *P); return O; }
static FVector Vec(const TArray<TSharedPtr<FJsonValue>>& A) { return FVector(A[0]->AsNumber(), A[1]->AsNumber(), A.Num() > 2 ? A[2]->AsNumber() : 0); }

bool ATMFighter::LoadKit(const FString& Key)
{
	FString T; TSharedPtr<FJsonObject> J; if (!FFileHelper::LoadFileToString(T, *(FPaths::ProjectContentDir() / TEXT("Tianming/Data/moves.json"))) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), J)) { UE_LOG(LogTemp, Error, TEXT("TM moves.json unreadable")); return false; }
	const TSharedPtr<FJsonObject> K = J->GetObjectField(Key); auto Num = [](const TSharedPtr<FJsonObject>& O, const TCHAR* N, double D) { double V = D; O->TryGetNumberField(N, V); return float(V); }; auto Str = [](const TSharedPtr<FJsonObject>& O, const TCHAR* N) { FString V; O->TryGetStringField(N, V); return V; };
	Kit = FTMKit(); Kit.Mesh = Str(K, TEXT("mesh")); Kit.Scale = Num(K, TEXT("scale"), 1); Kit.Yaw = Num(K, TEXT("yaw"), -90); Kit.Z = Num(K, TEXT("z"), 0); Kit.TipBone = FName(Str(K, TEXT("tip"))); Kit.BaseBone = FName(Str(K, TEXT("base"))); Kit.HeadBone = FName(Str(K, TEXT("head"))); const TArray<TSharedPtr<FJsonValue>>* A; if (K->TryGetArrayField(TEXT("tipoff"), A)) Kit.TipOff = Vec(*A); if (K->TryGetArrayField(TEXT("baseoff"), A)) Kit.BaseOff = Vec(*A); Kit.Tip2 = FName(Str(K, TEXT("tip2"))); if (K->TryGetArrayField(TEXT("tip2off"), A)) Kit.Tip2Off = Vec(*A); if (K->TryGetArrayField(TEXT("base2off"), A)) Kit.Base2Off = Vec(*A); const FString Lib = Str(K, TEXT("lib"));
	auto Full = [&](const FString& P) { return P.StartsWith(TEXT("/")) ? P : Lib + P; };
	USkeletalMesh* SM = Cast<USkeletalMesh>(Asset(Kit.Mesh)); if (!SM) return false; Keep.Add(SM); USkeletalMeshComponent* Me = GetMesh(); Me->SetSkeletalMesh(SM); Me->SetAnimInstanceClass(UTMAnim::StaticClass()); Me->SetRelativeScale3D(FVector(Kit.Scale)); Me->SetRelativeLocationAndRotation(FVector(0, 0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() + Kit.Z), FRotator(0, Kit.Yaw, 0)); Me->SetCollisionEnabled(ECollisionEnabled::NoCollision); Me->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; Me->bEnableUpdateRateOptimizations = false; Me->SetBoundsScale(1.35f); Me->bForceMipStreaming = true; Me->bCastDynamicShadow = true; Me->SetForcedLOD(1); Me->SetLightingChannels(true, true, false);
	if (K->TryGetArrayField(TEXT("mats"), A)) for (int32 i = 0; i < A->Num(); ++i) if (UMaterialInterface* M = Cast<UMaterialInterface>(Asset((*A)[i]->AsString()))) Me->SetMaterial(i, M);
	const FString Wp = Str(K, TEXT("weapon")); if (!Wp.IsEmpty()) { Weapon->SetStaticMesh(Cast<UStaticMesh>(Asset(Wp))); Weapon->AttachToComponent(Me, FAttachmentTransformRules::SnapToTargetIncludingScale, FName(Str(K, TEXT("weaponbone")))); if (K->TryGetArrayField(TEXT("weaponpos"), A)) Weapon->SetRelativeLocation(Vec(*A)); if (K->TryGetArrayField(TEXT("weaponrot"), A)) { const FVector R = Vec(*A); Weapon->SetRelativeRotation(FRotator(R.X, R.Y, R.Z)); } }
	UTMAnim* I = An(); if (!I) return false; auto Seq = [&](const FString& P) { UAnimSequence* S = Cast<UAnimSequence>(Asset(Full(P))); if (S) Keep.Add(S); return S; };
	for (auto& C : K->GetObjectField(TEXT("clips"))->Values) { const TArray<TSharedPtr<FJsonValue>>* L; FString P; float Sp = 0; if (C.Value->TryGetArray(L)) { P = (*L)[0]->AsString(); Sp = (*L)[1]->AsNumber(); } else P = C.Value->AsString(); if (UAnimSequence* S = Seq(P)) { const FName N(*FString(C.Key)); I->Clips.Add(N, S); if (Sp <= 0) Sp = S->ExtractRootMotionFromRange(0, S->GetPlayLength(), FAnimExtractContext()).GetTranslation().Size2D() / FMath::Max(S->GetPlayLength(), .01f); I->ClipSpeed.Add(N, Sp * Kit.Scale); UE_LOG(LogTemp, Display, TEXT("TM clip %s %s len %.2f speed %.0f"), *Key, *N.ToString(), S->GetPlayLength(), Sp); } }
	if (K->TryGetArrayField(TEXT("chains"), A)) for (auto& V : *A) { const TSharedPtr<FJsonObject> O = V->AsObject(); FTMChain C; for (auto& B : O->GetArrayField(TEXT("b"))) C.Bones.Add(FName(B->AsString())); C.Stiff = Num(O, TEXT("k"), .12); C.Damp = Num(O, TEXT("d"), .9); C.Grav = Num(O, TEXT("g"), 1); I->ChainDefs.Add(C); }
	const TSharedPtr<FJsonObject>* Vo; if (K->TryGetObjectField(TEXT("voice"), Vo)) for (auto& V : (*Vo)->Values) { TArray<FString> L; for (auto& P : V.Value->AsArray()) { L.Add(P->AsString()); Keep.Add(Asset(P->AsString())); } Kit.Voice.Add(FName(*FString(V.Key)), L); }
	const TSharedPtr<FJsonObject>* Fo; if (K->TryGetObjectField(TEXT("fx"), Fo)) for (auto& V : (*Fo)->Values) { Kit.Fx.Add(FName(*FString(V.Key)), V.Value->AsString()); Keep.Add(Asset(V.Value->AsString())); }
	for (auto& V : K->GetObjectField(TEXT("moves"))->Values)
	{
		const TSharedPtr<FJsonObject> O = V.Value->AsObject(); FTMMove M; M.Name = FName(*FString(V.Key)); UAnimSequence* S = Seq(Str(O, TEXT("clip"))); if (!S) continue; M.Seq = S; const float L = S->GetPlayLength(); M.From = Num(O, TEXT("from"), 0); M.To = FMath::Min(Num(O, TEXT("to"), L), L); M.Rate = Num(O, TEXT("rate"), 1); M.BlendIn = Num(O, TEXT("in"), .10); M.BlendOut = Num(O, TEXT("out"), .24); M.Cancel = Num(O, TEXT("cancel"), M.To); M.Turn = Num(O, TEXT("turn"), 0); M.bRoot = Num(O, TEXT("root"), 0) != 0; M.RootScale = Num(O, TEXT("root"), 1) * Kit.Scale; M.bSuper = Num(O, TEXT("super"), 0) > 0; M.bAdd = S->IsValidAdditive(); M.Then = FName(Str(O, TEXT("then"))); M.bHold = Num(O, TEXT("hold"), 0) > 0; if (O->TryGetArrayField(TEXT("arc"), A)) for (auto& Q : *A) M.Arc.Add(Vec(Q->AsArray()));
		if (O->TryGetArrayField(TEXT("hits"), A)) for (auto& Q : *A) { const TSharedPtr<FJsonObject> H = Q->AsObject(); FTMHit X; X.T0 = Num(H, TEXT("t0"), 0); X.T1 = Num(H, TEXT("t1"), 0); X.Dmg = Num(H, TEXT("dmg"), 10); X.Poise = Num(H, TEXT("poise"), 10); X.Reach = Num(H, TEXT("reach"), 220); X.Radius = Num(H, TEXT("r"), 90); X.Yaw = Num(H, TEXT("yaw"), 0); X.Arc = Num(H, TEXT("arc"), 75); X.Heavy = Num(H, TEXT("heavy"), 0); X.bAoe = Num(H, TEXT("aoe"), 0) > 0; M.Hits.Add(X); }
		if (O->TryGetArrayField(TEXT("cues"), A)) for (auto& Q : *A) { const TArray<TSharedPtr<FJsonValue>>& C = Q->AsArray(); M.Cues.Add({ float(C[0]->AsNumber()), C[1]->AsString(), C.Num() > 2 ? FName(C[2]->AsString()) : NAME_None, C.Num() > 3 ? float(C[3]->AsNumber()) : 1.f }); }
		if (O->TryGetArrayField(TEXT("lunge"), A)) for (auto& Q : *A) M.Lunge.Add(Vec(Q->AsArray())); if (O->TryGetArrayField(TEXT("speed"), A)) for (auto& Q : *A) M.Speed.Add(FVector2D(Vec(Q->AsArray())));
		Kit.Moves.Add(M.Name, M);
	}
	for (auto& M : Kit.Moves) if (!M.Value.Then.IsNone()) M.Value.Next = Kit.Moves.Find(M.Value.Then);
	UE_LOG(LogTemp, Display, TEXT("TM kit %s: %d clips, %d moves, height %.0f"), *Key, I->Clips.Num(), Kit.Moves.Num(), SM->GetBounds().BoxExtent.Z * 2 * Kit.Scale); return true;
}
void ATMFighter::BeginPlay() { Super::BeginPlay(); Facing = FaceWant = GetActorRotation().Yaw; if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tianming/Materials/M_Trail.M_Trail"))) TrailM = UMaterialInstanceDynamic::Create(M, this); }

FVector ATMFighter::Point(FName B) const { return !B.IsNone() && (GetMesh()->GetBoneIndex(B) != INDEX_NONE || GetMesh()->DoesSocketExist(B)) ? GetMesh()->GetSocketLocation(B) : GetActorLocation(); }
FVector ATMFighter::Head() const { return Point(Kit.HeadBone); }
bool ATMFighter::Do(FName N, float At) { const FTMMove* M = Kit.Moves.Find(N); if (!M || !An()) return false; Struck.Reset(); An()->Play(M, At); bHyper = M->bSuper; return true; }
void ATMFighter::HitStop(float T) { Stop = FMath::Max(Stop, T); }
void ATMFighter::PlayFx(const FString& N, const FVector& P, const FRotator& R, float S)
{
	const FString* F = Kit.Fx.Find(FName(*N)); UObject* O = F ? Asset(*F) : nullptr; if (UParticleSystem* C = Cast<UParticleSystem>(O)) UGameplayStatics::SpawnEmitterAtLocation(this, C, P, R, FVector(S), true); else if (UNiagaraSystem* Ng = Cast<UNiagaraSystem>(O)) UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, Ng, P, R, FVector(S), true);
}
void ATMFighter::Say(FName N, float V, float Pitch) { if (const TArray<FString>* L = Kit.Voice.Find(N)) if (USoundBase* S = Cast<USoundBase>(Asset((*L)[FMath::RandRange(0, L->Num() - 1)]))) UGameplayStatics::PlaySoundAtLocation(this, S, Head(), V * FTMAudio::Master, VoiceP * Pitch * FMath::FRandRange(.96f, 1.04f), 0, FTMAudio::Atten(9000)); }
/** what: "s:Sound" "fx:Name" "dust" "slam" "gold" "shake" "trail" "ghost" "step" */
void ATMFighter::Cue(const FTMCue& C)
{
	const FVector P = C.Bone.IsNone() ? GetActorLocation() - FVector(0, 0, GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) : C.Bone == "tip" ? GetMesh()->GetSocketTransform(Kit.TipBone).TransformPosition(Kit.TipOff) : Point(C.Bone);
	if (C.What.StartsWith(TEXT("s:"))) FTMAudio::At(this, FName(*C.What.Mid(2)), P, C.V, 1, 9000); else if (C.What.StartsWith(TEXT("fx:"))) PlayFx(C.What.Mid(3), P, FRotator(0, Facing, 0), C.V);
	else if (C.What.StartsWith(TEXT("v:"))) Say(FName(*C.What.Mid(2)), C.V);
	else if (C.What == TEXT("dust")) ATMFX::Dust(this, P, C.V); else if (C.What == TEXT("slam") || C.What == TEXT("gold")) { ATMFX::Slam(this, P, C.V, C.What == TEXT("gold")); const APlayerCameraManager* M = UGameplayStatics::GetPlayerCameraManager(this, 0); ATMFX::Shake(FMath::Clamp(.75f * C.V * FMath::Clamp(1.4f - FVector::Dist(M ? M->GetCameraLocation() : P, P) / 3000, .2f, 1.f), 0.f, 1.f)); FTMAudio::At(this, "Slam", P, FMath::Min(1.f, .75f * C.V), 1, 9000); }
	else if (C.What == TEXT("shake")) ATMFX::Shake(C.V); else if (C.What == TEXT("trail")) TrailOn = C.V; else if (C.What == TEXT("ghost")) Ghost(FLinearColor(1, .6f, .2f), C.V);
}

void ATMFighter::Combat()
{
	UTMAnim* A = An(); const FTMMove* M = A->Move; if (!M) return; const float a = A->PrevT, b = A->T; for (const FTMCue& C : M->Cues) if (C.T >= a && C.T < b) Cue(C); if (A->Move != M || !Foe.IsValid() || Foe->bDead) return;
	for (int32 i = 0; i < M->Hits.Num(); ++i)
	{
		const FTMHit& H = M->Hits[i]; if (b < H.T0 || a > H.T1 || Struck.Contains(i)) continue; ATMFighter* F = Foe.Get(); const FVector My = GetActorLocation(), Th = F->GetActorLocation(); bool bHit = false; const FVector Tip = GetMesh()->GetSocketTransform(Kit.TipBone).TransformPosition(Kit.TipOff);
		if (H.bAoe) { const FVector C = H.Reach > 1 ? My + FRotator(0, Facing + H.Yaw, 0).Vector() * H.Reach : My; bHit = FVector::Dist2D(C, Th) < H.Radius + F->Radius && FMath::Abs(Th.Z - My.Z) < 180; }
		else { const float D = FVector::Dist2D(My, Th) - F->Radius; bHit = D < H.Reach && FMath::Abs(FMath::FindDeltaAngleDegrees(Facing + H.Yaw, YawTo(Th))) < H.Arc && FMath::Abs(Th.Z - My.Z) < 230; if (!bHit) { const FVector Q = FMath::ClosestPointOnSegment(Th, Line[0].A, Tip); bHit = FVector::Dist2D(Q, Th) < F->Radius + 22 && FMath::Abs(Q.Z - Th.Z) < F->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 15; } }
		if (!bHit) continue; Struck.Add(i); FVector At = FMath::Lerp(Th, FVector(Tip.X, Tip.Y, FMath::Clamp(Tip.Z, Th.Z - 60, Th.Z + 70)), .25f); At = Th + (My - Th).GetSafeNormal2D() * F->Radius * .8f + FVector(0, 0, At.Z - Th.Z); FTMHit K = H; K.Dmg *= DmgScale(); F->TakeBlow(this, K, At, (Th - My).GetSafeNormal2D());
	}
}
void ATMFighter::Lunging(float Dt)
{
	UTMAnim* A = An(); FVector D = FRotator(0, Facing, 0).RotateVector(A->TakeRoot()); if (const FTMMove* M = A->Move) for (const FVector& L : M->Lunge) { const float t0 = FMath::Max<float>(A->PrevT, L.X), t1 = FMath::Min<float>(A->T, L.Y); if (t1 > t0 && L.Z < 0) { const float G = Foe.IsValid() ? FMath::Clamp(DistTo(Foe.Get()) - Radius - Foe->Radius - 60, 0.f, float(-L.Z)) : -L.Z * .5f; D += FRotator(0, Facing, 0).Vector() * G * (t1 - t0) / FMath::Max<float>(L.Y - t0, .001f); } else if (t1 > t0) D += FRotator(0, Facing, 0).Vector() * L.Z * (t1 - t0) / (L.Y - L.X); }
	float H0 = 0; if (const FTMMove* M = A->Move) for (const FVector& R : M->Arc) { const float u = (A->T - R.X) / (R.Y - R.X); if (u > 0 && u < 1) H0 = R.Z * 4 * u * (1 - u); } if (FMath::Abs(H0 - Hop) > .01f) { Hop = H0; GetMesh()->SetRelativeLocation(FVector(0, 0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight() + Kit.Z + Hop)); }
	if (D.IsNearlyZero(.01)) return; if (Foe.IsValid() && !Foe->bDead) { const FVector T = Foe->GetActorLocation() - GetActorLocation(); const float Gap = T.Size2D() - Radius - Foe->Radius - 12; const FVector N = T.GetSafeNormal2D(); const float In = FVector::DotProduct(D, N); if (In > FMath::Max(Gap, 0.f) && FMath::Abs(T.Z) < 200) D -= N * (In - FMath::Max(Gap, 0.f)); }
	FHitResult H; GetCharacterMovement()->SafeMoveUpdatedComponent(D, GetActorRotation(), true, H); if (H.bBlockingHit) { const FVector R = FVector::VectorPlaneProject(D * (1 - H.Time), H.Normal); GetCharacterMovement()->SafeMoveUpdatedComponent(R, GetActorRotation(), true, H); }
}
void ATMFighter::OnFoot(const FVector& P) { ATMFX::Step(this, P, 1); FTMAudio::At(this, FName(*FString::Printf(TEXT("Step%d"), FMath::RandRange(1, 4))), P, .30f, 1, 3500); }
void ATMFighter::Feet(float Dt)
{
	const FName N[2] = { "foot_l", "foot_r" }; const float Base = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); const bool bGr = GetCharacterMovement()->IsMovingOnGround(); FootT -= Dt; const float Sp = GetVelocity().Size2D();
	for (int32 i = 0; i < 2; ++i)
	{
		const FVector F = Point(N[i]); FHitResult H; FCollisionQueryParams Q(NAME_None, true, this); if (Foe.IsValid()) Q.AddIgnoredActor(Foe.Get()); An()->FootTarget[i] = bGr && Sp < 60 && GetWorld()->LineTraceSingleByObjectType(H, FVector(F.X, F.Y, Base + 45), FVector(F.X, F.Y, Base - 40), FCollisionObjectQueryParams(ECC_WorldStatic), Q) ? FMath::Clamp(H.ImpactPoint.Z - Base, -28.f, 34.f) / Kit.Scale : 0;
		const bool bD = F.Z - Base < 17 * Kit.Scale; if (bD && !FootWas[i] && bGr && Sp > 90) OnFoot(FVector(F.X, F.Y, Base + 3)); FootWas[i] = bD;
	}
}
void ATMFighter::DrawTrail(float Dt)
{
	TrailOn -= Dt; bool bHot = false; if (const FTMMove* M = An()->Move) for (const FTMHit& H : M->Hits) bHot |= !H.bAoe && An()->T > H.T0 - .07f && An()->T < H.T1 + .05f; bHot |= TrailOn > 0; const float Life = .24f;
	for (int32 w = 0; w < 2; ++w)
	{
		FTrailLine& Ln = Line[w]; const FName Bn = w ? Kit.Tip2 : Kit.TipBone; if (Bn.IsNone()) continue; const FTransform TT = GetMesh()->GetSocketTransform(Bn); const FVector A = TT.TransformPosition(w ? Kit.Tip2Off : Kit.TipOff), B = w ? TT.TransformPosition(Kit.Base2Off) : GetMesh()->GetSocketTransform(Kit.BaseBone).TransformPosition(Kit.BaseOff);
		for (FTrailPt& P : Ln.TP) P.Age += Dt; Ln.TP.RemoveAll([Life](const FTrailPt& P) { return P.Age > Life; });
		if (bHot && !Ln.A.IsZero() && FVector::DistSquared(A, Ln.A) < 900.0 * 900.0) { const int32 n = FMath::Clamp(int32(FVector::Dist(A, Ln.A) / 12), 1, 18); const FVector Va = (A - Ln.A2) * .5f, Vb = (B - Ln.B2) * .5f; for (int32 i = 1; i <= n; ++i) { const float t = i / float(n); Ln.TP.Add({ FMath::CubicInterp(Ln.A, Va, A, A - Ln.A, t), FMath::CubicInterp(Ln.B, Vb, B, B - Ln.B, t), Dt * (1 - t) }); } }
		Ln.A2 = Ln.A; Ln.B2 = Ln.B; Ln.A = A; Ln.B = B; if (Ln.TP.Num() < 3) { Trail->ClearMeshSection(w); continue; }
		TArray<FVector> V, Nn; TArray<int32> T; TArray<FVector2D> U; TArray<FColor> C; TArray<FProcMeshTangent> G; for (int32 i = 0; i < Ln.TP.Num(); ++i) { const FTrailPt& P = Ln.TP[i]; const float a = P.Age / Life; V.Add(P.A); V.Add(P.B); U.Add(FVector2D(a, 1)); U.Add(FVector2D(a, 0)); const uint8 q = 255 * FMath::Min(1.f, i / 4.f); C.Add(FColor(255, 255, 255, q)); C.Add(FColor(255, 255, 255, q)); if (i && FVector::DistSquared(P.A, Ln.TP[i - 1].A) < 160.0 * 160.0) { const int32 k = i * 2; T.Append({ k - 2, k - 1, k, k, k - 1, k + 1 }); } }
		if (T.Num() < 3) { Trail->ClearMeshSection(w); continue; } Trail->SetWorldTransform(FTransform::Identity); Trail->CreateMeshSection(w, V, T, Nn, U, C, G, false); if (TrailM) { TrailM->SetVectorParameterValue("Color", TrailC); TrailM->SetScalarParameterValue("Power", TrailP); Trail->SetMaterial(w, TrailM); }
	}
}
void ATMFighter::Ghost(const FLinearColor& Col, float L)
{
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Tianming/Materials/M_Ghost.M_Ghost")); if (!M) return; UPoseableMeshComponent* P = NewObject<UPoseableMeshComponent>(this); P->SetSkinnedAssetAndUpdate(GetMesh()->GetSkeletalMeshAsset()); P->SetUsingAbsoluteLocation(true); P->SetUsingAbsoluteRotation(true); P->SetUsingAbsoluteScale(true); P->SetCastShadow(false); P->SetCollisionEnabled(ECollisionEnabled::NoCollision); P->RegisterComponent(); P->SetWorldTransform(GetMesh()->GetComponentTransform()); P->CopyPoseFromSkeletalComponent(GetMesh()); UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(M, this); D->SetVectorParameterValue("Color", Col); for (int32 i = 0; i < P->GetNumMaterials(); ++i) P->SetMaterial(i, D); Ghosts.Add({ P, D, 0, L });
}
void ATMFighter::Tick(float Dt)
{
	const float Rd = FApp::GetDeltaTime(); if (Stop > 0) { Stop -= Rd; CustomTimeDilation = Stop > 0 ? .02f : 1.f; } else CustomTimeDilation = 1; if (Frozen > 0) { Frozen -= Dt; GetMesh()->GlobalAnimRateScale = 0; } else GetMesh()->GlobalAnimRateScale = 1;
	Super::Tick(Dt); UTMAnim* A = An(); if (!A) return; for (int32 i = Ghosts.Num() - 1; i >= 0; --i) { FGhost& G = Ghosts[i]; G.Age += Rd; if (G.M.IsValid()) G.M->SetScalarParameterValue("Opacity", FMath::Square(FMath::Max(0.f, 1 - G.Age / G.Life))); if (G.Age > G.Life) { if (G.C.IsValid()) G.C->DestroyComponent(); Ghosts.RemoveAt(i); } }
	if (Frozen > 0) { GetCharacterMovement()->Velocity = FVector::ZeroVector; return; } const float D = FMath::FindDeltaAngleDegrees(Facing, FaceWant), Mx = FaceRate * Dt; Facing = FRotator::NormalizeAxis(Facing + FMath::Clamp(D * FMath::Min(1.f, Dt * 16.f), -Mx, Mx)); SetActorRotation(FRotator(0, Facing, 0)); A->Yaw = Facing; A->Vel = GetVelocity(); A->bAir = GetCharacterMovement()->IsFalling(); Lunging(Dt); Combat(); Feet(Dt); DrawTrail(Dt);
}
