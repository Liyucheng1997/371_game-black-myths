#include "TMAnim.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimationPoseData.h"
#include "AnimationRuntime.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "TwoBoneIK.h"

void FTMAnimProxy::PreUpdate(UAnimInstance* I, float Dt)
{
	FAnimInstanceProxy::PreUpdate(I, Dt); UTMAnim* A = CastChecked<UTMAnim>(I); In = A->In; if (!bChainsSet || Chains.Num() != A->ChainDefs.Num()) { Chains = A->ChainDefs; bChainsSet = true; }
	if (const USkeletalMeshComponent* M = I->GetSkelMeshComponent()) In.ToWorld = M->GetComponentTransform();
}

static void Sample(const FTMLayer& L, FCompactPose& P, const FBoneContainer& C)
{
	P.SetBoneContainer(&C); FBlendedCurve Cv; Cv.InitFrom(C); UE::Anim::FStackAttributeContainer At; FAnimationPoseData D(P, Cv, At); const float Len = L.Seq->GetPlayLength(); const double T = L.bLoop ? FMath::Fmod(FMath::Max(L.Time, 0.f), Len) : FMath::Clamp(L.Time, 0.f, Len - .001f);
	L.Seq->GetAnimationPose(D, FAnimExtractContext(T, true, FDeltaTimeRecord(), L.bLoop)); FTransform& R = P[FCompactPoseBoneIndex(0)]; R.SetTranslation(FVector::ZeroVector);
}
/** additive clips (hit reactions) are layered over whatever is playing */
static void AddOn(const FTMLayer& L, FCompactPose& P, const FBoneContainer& C)
{
	FCompactPose Q; Q.SetBoneContainer(&C); Q.ResetToAdditiveIdentity(); FBlendedCurve Cv, C2; Cv.InitFrom(C); C2.InitFrom(C); UE::Anim::FStackAttributeContainer At, A2; FAnimationPoseData D(Q, Cv, At), B(P, C2, A2); L.Seq->GetAnimationPose(D, FAnimExtractContext(double(FMath::Clamp(L.Time, 0.f, L.Seq->GetPlayLength() - .001f)), true));
	FAnimationRuntime::AccumulateAdditivePose(B, D, L.Weight, L.Seq->GetAdditiveAnimType()); P.NormalizeRotations();
}
static void BlendTo(FCompactPose& A, const FCompactPose& B, float W) { for (const FCompactPoseBoneIndex I : A.ForEachBoneIndex()) { FTransform& X = A[I]; FTransform Y = B[I]; X.Blend(X, Y, W); } }

bool FTMAnimProxy::Evaluate(FPoseContext& Out)
{
	const FBoneContainer& C = Out.Pose.GetBoneContainer(); bool bAny = false; float Sum = 0;
	for (const FTMLayer& L : In.Base)
	{
		if (!L.Seq || L.Weight < .003f) continue; Sum += L.Weight; if (!bAny) { Sample(L, Out.Pose, C); bAny = true; continue; }
		FCompactPose Q; Sample(L, Q, C); BlendTo(Out.Pose, Q, L.Weight / Sum);
	}
	if (!bAny) Out.ResetToRefPose();
	auto Bone = [&C](FName N) { const int32 M = C.GetPoseBoneIndexForBoneName(N); return M == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : C.MakeCompactPoseIndex(FMeshPoseBoneIndex(M)); };
	for (int32 k = 1; k >= 0; --k)
	{
		const FTMLayer& L = In.Act[k]; if (!L.Seq || L.Weight < .003f) continue; if (L.Seq->IsValidAdditive()) { AddOn(L, Out.Pose, C); continue; } FCompactPose Q; Sample(L, Q, C);
		if (k == 0 && In.Upper > .01f)
		{
			const FCompactPoseBoneIndex S = Bone("spine_01"); TArray<uint8, TInlineAllocator<256>> Up; Up.SetNumZeroed(Out.Pose.GetNumBones());
			for (const FCompactPoseBoneIndex I : Out.Pose.ForEachBoneIndex()) { const FCompactPoseBoneIndex P = C.GetParentBoneIndex(I); Up[I.GetInt()] = I == S || (P.GetInt() >= 0 && Up[P.GetInt()]); FTransform& X = Out.Pose[I]; X.Blend(X, Q[I], Up[I.GetInt()] ? L.Weight : L.Weight * (1 - In.Upper)); }
		}
		else BlendTo(Out.Pose, Q, L.Weight);
	}
	Out.Pose.NormalizeRotations();

	FCSPose<FCompactPose> CS; CS.InitPose(Out.Pose);
	auto Rot = [&](FName N, const FQuat& Q) { const FCompactPoseBoneIndex B = Bone(N); if (B.GetInt() < 0) return; FTransform X = CS.GetComponentSpaceTransform(B); X.SetRotation(Q * X.GetRotation()); CS.SetComponentSpaceTransform(B, X); };
	const FVector Side(1, 0, 0), Fwd(0, 1, 0), Up(0, 0, 1);              // meshes face +y
	if (FMath::Abs(In.LeanRoll) + FMath::Abs(In.LeanPitch) > .2f) Rot("pelvis", FQuat(Fwd, FMath::DegreesToRadians(In.LeanRoll)) * FQuat(Side, FMath::DegreesToRadians(-In.LeanPitch)));
	const float Fd = In.Flinch.Size(); if (Fd > .2f) { const FQuat Q(In.Flinch / Fd, FMath::DegreesToRadians(Fd / 3)); for (const FName N : { FName("spine_01"), FName("spine_02"), FName("spine_03") }) Rot(N, Q); }
	if (In.Look.SizeSquared() > 1) { const FQuat Q = FQuat(Up, FMath::DegreesToRadians(In.Look.X * .5f)) * FQuat(Side, FMath::DegreesToRadians(-In.Look.Y * .5f)); Rot("neck_01", Q); Rot("head", Q); }
	if (FMath::Abs(In.FootL) + FMath::Abs(In.FootR) + FMath::Abs(In.Pelvis) > .3f)
	{
		const FCompactPoseBoneIndex Pv = Bone("pelvis"); if (Pv.GetInt() >= 0)
		{
			FTransform X = CS.GetComponentSpaceTransform(Pv); X.AddToTranslation(FVector(0, 0, In.Pelvis)); CS.SetComponentSpaceTransform(Pv, X);
			const FName N[2][3] = { { "thigh_l", "calf_l", "foot_l" }, { "thigh_r", "calf_r", "foot_r" } };
			for (int32 s = 0; s < 2; ++s)
			{
				const FCompactPoseBoneIndex A = Bone(N[s][0]), B = Bone(N[s][1]), D = Bone(N[s][2]); if (A.GetInt() < 0 || B.GetInt() < 0 || D.GetInt() < 0) continue; FTransform TA = CS.GetComponentSpaceTransform(A), TB = CS.GetComponentSpaceTransform(B), TD = CS.GetComponentSpaceTransform(D); const FQuat FR = TD.GetRotation();
				const FVector E = TD.GetLocation() + FVector(0, 0, (s ? In.FootR : In.FootL) - In.Pelvis), J = TB.GetLocation() + FVector(0, 60, 0); AnimationCore::SolveTwoBoneIK(TA, TB, TD, J, E, false, 1.0, 1.0); TD.SetRotation(FR); CS.SetComponentSpaceTransform(A, TA); CS.SetComponentSpaceTransform(B, TB); CS.SetComponentSpaceTransform(D, TD);
			}
		}
	}
	// hair, cloth and tail: verlet chains that follow the animation with a lag
	const float Dt = FMath::Clamp(In.Dt, .001f, .05f), K = Dt * 60.f;
	for (FTMChain& H : Chains)
	{
		TArray<FCompactPoseBoneIndex, TInlineAllocator<12>> I; for (const FName N : H.Bones) { const FCompactPoseBoneIndex B = Bone(N); if (B.GetInt() >= 0) I.Add(B); } if (I.Num() < 2) continue;
		TArray<FTransform, TInlineAllocator<12>> X; for (auto B : I) X.Add(CS.GetComponentSpaceTransform(B)); const int32 n = I.Num() + 1; const FVector Tip = X.Last().GetLocation() + (X.Last().GetLocation() - X[X.Num() - 2].GetLocation());     // virtual end point
		auto Want = [&](int32 i) { return In.ToWorld.TransformPosition(i < X.Num() ? X[i].GetLocation() : Tip); };
		const bool bNew = H.P.Num() != n || In.bReset || FVector::DistSquared(H.P[0], Want(0)) > 300.0 * 300.0; if (bNew) { H.P.SetNum(n); H.Q.SetNum(n); for (int32 i = 0; i < n; ++i) H.P[i] = H.Q[i] = Want(i); }
		H.P[0] = H.Q[0] = Want(0); FVector Shift = FVector::ZeroVector;
		for (int32 i = 1; i < n; ++i)
		{
			const FVector V = (H.P[i] - H.Q[i]) * FMath::Pow(H.Damp, K); H.Q[i] = H.P[i]; const float Tm = i / float(n - 1); H.P[i] += V + (FVector(0, 0, -980.f * H.Grav) + In.Wind * Tm) * Dt * Dt * 1.0f;
			const FVector Anim = H.P[i - 1] + (Want(i) - Want(i - 1)); H.P[i] = FMath::Lerp(H.P[i], Anim, 1 - FMath::Pow(1 - H.Stiff * (1.25f - Tm * .6f), K)); const double L = FVector::Dist(Want(i), Want(i - 1)); H.P[i] = H.P[i - 1] + (H.P[i] - H.P[i - 1]).GetSafeNormal() * L;
		}
		for (int32 i = 0; i < I.Num(); ++i)
		{
			const FVector A = i + 1 < X.Num() ? X[i + 1].GetLocation() - X[i].GetLocation() : Tip - X[i].GetLocation(), B = In.ToWorld.InverseTransformPosition(H.P[i + 1]) - In.ToWorld.InverseTransformPosition(H.P[i]); if (A.SizeSquared() < 1e-4) continue;
			FTransform Y = X[i]; Y.SetLocation(In.ToWorld.InverseTransformPosition(H.P[i])); Y.SetRotation(FQuat::FindBetweenVectors(A, B) * X[i].GetRotation()); CS.SetComponentSpaceTransform(I[i], Y);
		}
	}
	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(CS, Out.Pose); Out.Pose.NormalizeRotations(); return true;
}

void UTMAnim::Play(const FTMMove* M, float At)
{
	if (!M || !M->Seq.IsValid()) return;
	if (Move && Move->Seq.IsValid() && ActW > .05f) { Old = Move->Seq.Get(); OldT = T; OldW = ActW; OldRate = Move->RateAt(T) * .4f; }
	Move = M; T = PrevT = At >= 0 ? At : M->From; ActW = 0; OutT = M->BlendOut; In.Upper = 0;
}
void UTMAnim::Stop(float O) { if (Move && Move->Seq.IsValid()) { Old = Move->Seq.Get(); OldT = T; OldW = FMath::Max(ActW, OldW); OldRate = .5f; OutT = FMath::Max(O, .02f); } Move = nullptr; ActW = 0; }
void UTMAnim::Hurt(const FVector& D, float Deg) { const FVector L = FRotator(0, -Yaw, 0).RotateVector(D.GetSafeNormal2D()); FlV += FVector(-L.X, L.Y, 0).GetSafeNormal() * Deg * 14.f; }

void UTMAnim::NativeUpdateAnimation(float Dt)
{
	Super::NativeUpdateAnimation(Dt); if (Dt <= 0) return; In.Dt = Dt; In.bReset = bTeleported; bTeleported = false;
	// ---- current move
	PrevT = T; if (Move)
	{
		const UAnimSequence* S = Move->Seq.Get(); T += Dt * Move->RateAt(T);
		if (Move->bRoot && S) { const FVector R = S->ExtractRootMotionFromRange(PrevT, FMath::Min(T, S->GetPlayLength()), FAnimExtractContext()).GetTranslation(); Root += FVector(R.Y, -R.X, 0) * Move->RootScale; }     // mesh +y is forward
		ActW = FMath::Min(1.f, ActW + Dt / FMath::Max(Move->BlendIn, .01f)); if (T >= Move->To) { if (Move->bHold) T = Move->To - .001f; else if (Move->Next) { const FTMMove* N = Move->Next; Play(N); } else Stop(Move->BlendOut); }
	}
	if (Move) OldW = FMath::Max(0.f, OldW - Dt / FMath::Max(Move->BlendIn * 1.6f, .02f)); else OldW = FMath::Max(0.f, OldW - Dt / OutT); if (OldW <= 0) Old = nullptr; else OldT += Dt * OldRate;
	auto Ease = [](float W) { return W * W * (3 - 2 * W); };
	In.Act[0] = Move ? FTMLayer{ Move->Seq.Get(), T, Ease(ActW), false } : FTMLayer(); In.Act[1] = Old ? FTMLayer{ Old, OldT, Move ? (ActW < 1 ? 1.f * Ease(FMath::Min(1.f, OldW * 1.6f)) : 0.f) : Ease(OldW), false } : FTMLayer();
	// ---- cycle
	const float Sp = Vel.Size2D(); IdleT += Dt; AirT = bAir ? AirT + Dt : 0; const FVector Lc = FRotator(0, -Yaw, 0).RotateVector(FVector(Vel.X, Vel.Y, 0)); const FVector2D Want = Sp > 8 ? FVector2D(Lc.X, Lc.Y) / Sp : Dir; Dir = FMath::Vector2DInterpTo(Dir, Want, Dt, 10.f);
	auto SpOf = [this](FName N, float D) { const float* F = ClipSpeed.Find(N); return F && *F > 20 ? *F : D; }; const float WS = SpOf("WalkF", 170), JS = SpOf("JogF", 480), SS = SpOf("Sprint", 720);
	Mv = FMath::FInterpTo(Mv, FMath::Clamp(Sp / (WS * .55f), 0.f, 1.f), Dt, 11.f); Run = FMath::FInterpTo(Run, Clip("WalkF") ? FMath::Clamp((Sp - WS * 1.15f) / FMath::Max(JS * .85f - WS * 1.15f, 1.f), 0.f, 1.f) : 1.f, Dt, 9.f); Spr = FMath::FInterpTo(Spr, Clip("Sprint") ? FMath::Clamp((Sp - JS * 1.12f) / FMath::Max(SS * .92f - JS * 1.12f, 1.f), 0.f, 1.f) : 0.f, Dt, 8.f); Air = FMath::FInterpTo(Air, bAir && AirT > .10f ? 1.f : 0.f, Dt, bAir ? 9.f : 14.f); Cmb = FMath::FInterpTo(Cmb, bCombat && Clip("IdleB") ? 1.f : 0.f, Dt, 5.f);
	In.Base.Reset(); auto Add = [this](FName N, float Tm, float W, bool L = true) { if (const UAnimSequence* S = Clip(N)) if (W > .003f) In.Base.Add({ S, Tm, W, L }); }; const float G = 1 - Air; Add("Idle", IdleT, ((1 - Mv) * (1 - Cmb) * G) + .0031f); Add("IdleB", IdleT, (1 - Mv) * Cmb * G);
	const UAnimSequence *Jg = Clip("JogF"), *Wk = Clip("WalkF"), *Sr = Clip("Sprint"); if (Jg)
	{
		const float Lw = Wk ? WS * Wk->GetPlayLength() : JS * Jg->GetPlayLength(), Lj = JS * Jg->GetPlayLength(), Ls = Sr ? SS * Sr->GetPlayLength() : Lj, Cyc = FMath::Lerp(FMath::Lerp(Lw, Lj, Run), Ls, Spr); Phase = FMath::Fmod(Phase + Dt * FMath::Max(Sp, 30.f) / FMath::Max(Cyc, 30.f), 1.f);
		const float F = FMath::Max(Dir.X, 0.0), B = FMath::Max(-Dir.X, 0.0), R = FMath::Max(Dir.Y, 0.0), L = FMath::Max(-Dir.Y, 0.0), S = FMath::Max(F + B + R + L, .01f); auto Dirs = [&](const TCHAR* P, float W) { const FName N[4] = { FName(FString(P) + "F"), FName(FString(P) + "B"), FName(FString(P) + "R"), FName(FString(P) + "L") }; const float w[4] = { F / S, B / S, R / S, L / S }; for (int32 i = 0; i < 4; ++i) { const FName Nn = Clip(N[i]) ? N[i] : N[0]; if (const UAnimSequence* A = Clip(Nn)) Add(Nn, Phase * A->GetPlayLength(), W * w[i]); } };
		if (Wk) Dirs(TEXT("Walk"), Mv * G * (1 - Run)); Dirs(TEXT("Jog"), Mv * G * Run * (1 - Spr)); if (Sr) Add("Sprint", Phase * Sr->GetPlayLength(), Mv * G * Run * Spr);
	}
	Add("Fall", IdleT, Air);
	// ---- additive life
	const float dY = FMath::FindDeltaAngleDegrees(LastYaw, Yaw) / Dt; LastYaw = Yaw; const float Free = 1 - Ease(ActW); In.LeanRoll = FMath::FInterpTo(In.LeanRoll, FMath::Clamp(-dY * .045f, -13.f, 13.f) * Mv * Run * Free, Dt, 6.f); In.LeanPitch = FMath::FInterpTo(In.LeanPitch, 0.f, Dt, 6.f);
	FlV += (-Fl * 190.f - FlV * 17.f) * FMath::Min(Dt, .03f); Fl += FlV * FMath::Min(Dt, .03f); In.Flinch = Fl.GetClampedToMaxSize(48);
	In.Look = FVector2D(FMath::FInterpTo(In.Look.X, FMath::Clamp(WantLookYaw, -62.f, 62.f) * (Move ? .35f : 1.f), Dt, 5.f), FMath::FInterpTo(In.Look.Y, FMath::Clamp(WantLookPitch, -30.f, 30.f) * (Move ? .35f : 1.f), Dt, 5.f));
	const float Pl = 1 - FMath::Clamp(Mv * 1.4f, 0.f, 1.f); In.FootL = FMath::FInterpTo(In.FootL, FootTarget[0] * Pl * G * Free, Dt, 14.f); In.FootR = FMath::FInterpTo(In.FootR, FootTarget[1] * Pl * G * Free, Dt, 14.f); In.Pelvis = FMath::FInterpTo(In.Pelvis, FMath::Min3(FootTarget[0], FootTarget[1], 0.f) * Pl * G * Free, Dt, 12.f);
	const float Tm = GetWorld() ? GetWorld()->GetTimeSeconds() : 0; In.Wind = FVector(260, 120, 30) * (.6f + .5f * FMath::Sin(Tm * 1.3f) + .35f * FMath::Sin(Tm * 3.1f + 1));
}
