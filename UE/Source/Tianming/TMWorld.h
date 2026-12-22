#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TMWorld.generated.h"

class UInstancedStaticMeshComponent;
class UPointLightComponent;

/** Builds the whole mountain at start-up from Content/Tianming/Data/layout.json: instanced scenery, sun, sky, mist and candle light. */
UCLASS()
class TIANMING_API ATMWorld : public AActor
{
	GENERATED_BODY()
public:
	ATMWorld();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	static ATMWorld* Get(const UObject* O);
	/** generator frame (x east, y north, metres) to Unreal */
	static FVector W(double X, double Y, double Z = 0) { return FVector(X * 100, -Y * 100, Z * 100); }
	static float Ground(const UObject* O, const FVector& P);

	UPROPERTY() TObjectPtr<class UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<class USkyLightComponent> Sky;
	UPROPERTY() TObjectPtr<class USkyAtmosphereComponent> Air;
	UPROPERTY() TObjectPtr<class UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<class UPostProcessComponent> Post;
	UPROPERTY() TObjectPtr<class UVolumetricCloudComponent> Cloud;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Meshes;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Fires;
	TArray<float> FireI;
	float Flash = 0;             // short exposure lift used by heavy hits
	void SetPhase(float T);      // 0 = calm dusk, 1 = boss enraged: redder light, thicker mist
	float Phase = 0, PhaseWant = 0;
private:
	void LoadLayout(); void Fire(const FVector& P, float I, float R, FLinearColor C, bool bShadow); void Ambient(const TCHAR* Mat, int32 N, float Size, bool bLeaf);
};
