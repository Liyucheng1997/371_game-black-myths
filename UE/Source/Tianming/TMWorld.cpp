#include "TMWorld.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/BodySetup.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

ATMWorld* ATMWorld::Get(const UObject* O)
{
	static TWeakObjectPtr<ATMWorld> C; UWorld* W = O ? O->GetWorld() : nullptr;
	if (C.IsValid() && C->GetWorld() == W) return C.Get();
	if (W) for (TActorIterator<ATMWorld> It(W); It; ++It) { C = *It; return *It; }
	return nullptr;
}
float ATMWorld::Ground(const UObject* O, const FVector& P)
{
	FHitResult H; FCollisionQueryParams Q; Q.bTraceComplex = true;
	return O->GetWorld()->LineTraceSingleByObjectType(H, P + FVector(0, 0, 250), P - FVector(0, 0, 3000), FCollisionObjectQueryParams(ECC_WorldStatic), Q) ? H.ImpactPoint.Z : P.Z;
}

static float Arg(const TCHAR* K, float D) { FParse::Value(FCommandLine::Get(), *FString::Printf(TEXT("-%s="), K), D); return D; }

ATMWorld::ATMWorld()
{
	PrimaryActorTick.bCanEverTick = true; RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Air = CreateDefaultSubobject<USkyAtmosphereComponent>("Air"); Air->SetupAttachment(RootComponent);
	Sun = CreateDefaultSubobject<UDirectionalLightComponent>("Sun"); Sun->SetupAttachment(RootComponent); Sun->SetMobility(EComponentMobility::Movable);
	Sky = CreateDefaultSubobject<USkyLightComponent>("Sky"); Sky->SetupAttachment(RootComponent); Sky->SetMobility(EComponentMobility::Movable); Sky->bRealTimeCapture = true;
	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>("Fog"); Fog->SetupAttachment(RootComponent);
	Post = CreateDefaultSubobject<UPostProcessComponent>("Post"); Post->SetupAttachment(RootComponent); Post->bUnbound = true;
}

void ATMWorld::BeginPlay()
{
	Super::BeginPlay();
	// low sun behind the right shoulder of the hall: long shafts through the firs and a rim on both fighters
	Sun->SetWorldRotation(FRotator(-Arg(TEXT("SunH"), 27.f), Arg(TEXT("SunA"), 152.f), 0)); Sun->SetIntensity(Arg(TEXT("Sun"), 8.5f)); Sun->SetUseTemperature(true); Sun->SetTemperature(Arg(TEXT("SunT"), 5200.f)); Sun->bAtmosphereSunLight = true; Sun->SetLightSourceAngle(.7f);
	Sun->SetVolumetricScatteringIntensity(Arg(TEXT("Shaft"), 1.9f)); Sun->DynamicShadowDistanceMovableLight = 30000; Sun->MarkRenderStateDirty();
	Sky->SetIntensity(Arg(TEXT("Sky"), 1.9f)); Sky->SetLightColor(FLinearColor(.86f, .94f, 1.f)); Sky->SetVolumetricScatteringIntensity(.7f); Sky->bLowerHemisphereIsBlack = false;
	Air->SetMieScatteringScale(.012f); Air->SetMieAnisotropy(.78f); Air->SetRayleighScatteringScale(.028f);
	Fog->SetFogDensity(Arg(TEXT("Fog"), .027f)); Fog->SetFogHeightFalloff(.055f); Fog->SetRelativeLocation(FVector(0, 0, -300)); Fog->SetFogInscatteringColor(FLinearColor(.0f, .0f, .0f)); Fog->SetSkyAtmosphereAmbientContributionColorScale(FLinearColor(.75f, .82f, .92f)); Fog->SetStartDistance(200); Fog->SetSecondFogDensity(.010f); Fog->SetSecondFogHeightFalloff(.6f); Fog->SetSecondFogHeightOffset(150);
	Fog->SetVolumetricFog(true); Fog->SetVolumetricFogDistance(9000); Fog->SetVolumetricFogExtinctionScale(Arg(TEXT("VFog"), 1.0f)); Fog->SetVolumetricFogScatteringDistribution(.55f); Fog->SetVolumetricFogAlbedo(FColor(236, 232, 224)); Fog->SetDirectionalInscatteringExponent(6); Fog->SetFogMaxOpacity(.985f);
	FPostProcessSettings& S = Post->Settings;
#define PP(N, V) S.bOverride_##N = true; S.N = V
	PP(AutoExposureMethod, AEM_Histogram); PP(AutoExposureBias, Arg(TEXT("EV"), .35f)); PP(AutoExposureMinBrightness, -1.2f); PP(AutoExposureMaxBrightness, 3.0f); PP(AutoExposureSpeedUp, 2.f); PP(AutoExposureSpeedDown, 1.2f); PP(LocalExposureHighlightContrastScale, .75f); PP(LocalExposureShadowContrastScale, .72f);
	PP(BloomIntensity, .55f); PP(BloomThreshold, -1.f); PP(LensFlareIntensity, .12f); PP(VignetteIntensity, .42f); PP(FilmGrainIntensity, .22f); PP(SceneFringeIntensity, .35f); PP(MotionBlurAmount, .30f); PP(MotionBlurMax, 4.f);
	PP(ColorSaturation, FVector4(.90, .92, .94, 1)); PP(ColorContrast, FVector4(1.09, 1.09, 1.09, 1)); PP(ColorGainHighlights, FVector4(1.05, 1.0, .93, 1)); PP(ColorGainShadows, FVector4(.93, .99, 1.07, 1)); PP(ColorOffsetShadows, FVector4(-.002, 0, .003, 0)); PP(FilmToe, .60f); PP(FilmSlope, .90f); PP(Sharpen, .5f);
	PP(LumenSceneLightingQuality, 1.f); PP(LumenFinalGatherQuality, 1.f); PP(LumenSceneViewDistance, 20000.f); PP(LumenMaxTraceDistance, 20000.f); PP(AmbientOcclusionIntensity, .5f);
#undef PP
	Cloud = NewObject<UVolumetricCloudComponent>(this); Cloud->SetupAttachment(RootComponent); if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst"))) Cloud->SetMaterial(M); Cloud->SetLayerBottomAltitude(3.2f); Cloud->SetLayerHeight(5.f); Cloud->RegisterComponent();
	LoadLayout();
	Ambient(TEXT("M_FallLeaf"), 620, .055f, true); Ambient(TEXT("M_Mote"), 750, 1.f, false);
}

void ATMWorld::LoadLayout()
{
	FString T; TSharedPtr<FJsonObject> J; const FString F = FPaths::ProjectContentDir() / TEXT("Tianming/Data/layout.json");
	if (!FFileHelper::LoadFileToString(T, *F) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), J)) { UE_LOG(LogTemp, Error, TEXT("TM layout missing")); return; }
	int32 Count = 0;
	for (auto& KV : J->GetObjectField(TEXT("instances"))->Values)
	{
		FString Dir, Name; FString(KV.Key).Split(TEXT("/"), &Dir, &Name); UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Tianming/Meshes/%s/%s.%s"), *Dir, *Name, *Name));
		if (!M) { UE_LOG(LogTemp, Warning, TEXT("TM mesh missing %s"), *Name); continue; }
		const bool bGrass = Name.Contains(TEXT("grass")), bSmall = bGrass || Name.Contains(TEXT("Leaves")) || Name.Contains(TEXT("fern")) || Name.Contains(TEXT("shrub")), bPlant = bSmall || Name.Contains(TEXT("tree_")) || Name.Contains(TEXT("sapling"));
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetMobility(EComponentMobility::Static); C->SetStaticMesh(M);
		const bool bCol = M->GetBodySetup() && (M->GetBodySetup()->AggGeom.GetElementCount() > 0 || M->GetBodySetup()->CollisionTraceFlag == CTF_UseComplexAsSimple);
		C->SetCollisionProfileName(bCol ? TEXT("BlockAll") : TEXT("NoCollision")); C->bAffectDistanceFieldLighting = !bGrass && !Name.Contains(TEXT("Leaves")); C->bAffectDynamicIndirectLighting = !bGrass; C->SetWorldPositionOffsetDisableDistance(bSmall ? 2200 : 4500); C->ShadowCacheInvalidationBehavior = bPlant ? EShadowCacheInvalidationBehavior::Rigid : EShadowCacheInvalidationBehavior::Auto;
		if (bGrass) { C->SetCastShadow(false); C->bCastContactShadow = true; C->SetCullDistances(0, 9000); }
		if (Name == TEXT("SM_Candles")) C->SetCastShadow(false);
		if (Name.Contains(TEXT("Peaks"))) { C->SetCastShadow(false); C->bAffectDistanceFieldLighting = false; }
		TArray<FTransform> X; for (auto& V : KV.Value->AsArray())
		{
			const TArray<TSharedPtr<FJsonValue>>& A = V->AsArray(); auto N = [&A](int32 i) { return A[i]->AsNumber(); };
			X.Add(FTransform(FRotator(N(5), -N(3), N(6)), W(N(0), N(1), N(2)), FVector(N(4))));
			if (Name == TEXT("SM_Lantern") && FMath::Abs(N(6)) < 45) Fire(W(N(0), N(1), N(2) + 1.98), 9, 900, FLinearColor(1, .45f, .15f), false);
			if (Name == TEXT("SM_Candles")) Fire(W(N(0), N(1), N(2) + .45), 4, 520, FLinearColor(1, .48f, .17f), false);
		}
		C->AddInstances(X, false, true); C->RegisterComponent(); Meshes.Add(C); Count += X.Num();
	}
	for (float x : { -8.f, 0.f, 8.f }) Fire(W(x, 33.5, 5.2), 130, 1700, FLinearColor(1, .40f, .13f), x == 0);     // glow inside the hall
	Fire(W(0, 12, 2.0), 9, 700, FLinearColor(1, .38f, .10f), false);
	UE_LOG(LogTemp, Display, TEXT("TM world %d instances, %d components, %d lights"), Count, Meshes.Num(), Fires.Num());
}

void ATMWorld::Fire(const FVector& P, float I, float R, FLinearColor C, bool bShadow)
{
	UPointLightComponent* L = NewObject<UPointLightComponent>(this); L->SetupAttachment(RootComponent); L->SetMobility(EComponentMobility::Movable); L->IntensityUnits = ELightUnits::Candelas; L->SetWorldLocation(P); L->SetIntensity(I); L->SetAttenuationRadius(R); L->SetLightColor(C); L->SetSourceRadius(6); L->SetCastShadows(bShadow); L->SetVolumetricScatteringIntensity(1.4f); L->MaxDrawDistance = 7000; L->MaxDistanceFadeRange = 1500; L->RegisterComponent(); Fires.Add(L); FireI.Add(I);
}

void ATMWorld::Ambient(const TCHAR* Mat, int32 N, float Size, bool bLeaf)
{
	UStaticMesh* Q = LoadObject<UStaticMesh>(nullptr, bLeaf ? TEXT("/Game/Tianming/Meshes/fx/SM_FXLeaf.SM_FXLeaf") : TEXT("/Game/Tianming/Meshes/fx/SM_FXQuad.SM_FXQuad")); UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/Tianming/Materials/%s.%s"), Mat, Mat)); if (!Q || !M) return;
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetupAttachment(RootComponent); C->SetStaticMesh(Q); C->SetMaterial(0, M); C->SetCastShadow(false); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->bAffectDistanceFieldLighting = false; C->SetBoundsScale(40); TArray<FTransform> X; FRandomStream R(3); for (int32 i = 0; i < N; ++i) X.Add(FTransform(FRotator::ZeroRotator, FVector(R.FRandRange(-1600, 1600), R.FRandRange(-1600, 1600), R.FRandRange(0, 1400)), FVector(1))); C->AddInstances(X, false, true); C->RegisterComponent();
}

void ATMWorld::SetPhase(float T) { PhaseWant = T; }
void ATMWorld::Tick(float Dt)
{
	Super::Tick(Dt); const float T = GetWorld()->GetTimeSeconds();
	for (int32 i = 0; i < Fires.Num(); ++i) Fires[i]->SetIntensity(FireI[i] * (.86f + .09f * FMath::Sin(T * 11 + i * 2.1f) * FMath::Sin(T * 6.3f + i) + .07f * FMath::PerlinNoise1D(T * 4 + i * 7.7f)));
	Phase = FMath::FInterpTo(Phase, PhaseWant, Dt, .6f); Flash = FMath::Max(0.f, Flash - Dt * 4);
	if (PhaseWant > 0 || Phase > .01f) { Sun->SetTemperature(FMath::Lerp(5200.f, 4400.f, Phase)); Fog->SetVolumetricFogExtinctionScale(FMath::Lerp(1.0f, .92f, Phase)); Post->Settings.ColorGainHighlights = FVector4(FMath::Lerp(1.05f, 1.07f, Phase), FMath::Lerp(1.f, .975f, Phase), FMath::Lerp(.93f, .91f, Phase), 1); }
	Post->Settings.AutoExposureBias = .35f + Flash * .5f;
}
