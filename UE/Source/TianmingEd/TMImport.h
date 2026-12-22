#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "TMImport.generated.h"

/** Editor-only helpers used by the Python asset scripts. */
UCLASS()
class UTMImport : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()
public:
	/** Builds a static mesh from a .mbin file. Collision: 0 none, 1 use the triangles, 2 one box. */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static class UStaticMesh* ImportMbin(const FString& File, const FString& PackagePath, bool bNanite, int32 Collision, float DistanceFieldScale, const FString& MaterialFolder);

	/** Connects a node to the two shading-model specific pins (clear coat, etc.) that Python cannot name. */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static bool ConnectCustomData(class UMaterial* Material, class UMaterialExpression* From, const FString& OutputName, int32 Index);

	/** Kind: 0 color, 1 normal map, 2 linear masks, 3 linear grayscale, 4 user interface. */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static class UTexture2D* ImportTexture(const FString& File, const FString& PackagePath, int32 Kind, bool bClamp);

	/** Mono or stereo 16-bit wav. */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static class USoundWave* ImportWav(const FString& File, const FString& PackagePath, bool bLoop, bool bStream);

	/** Builds a skinned mesh from a .mbsk file on the template mesh's skeleton, with joint positions taken from the source body. */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static class USkeletalMesh* ImportMbsk(const FString& File, const FString& PackagePath, class USkeletalMesh* Template, class USkeletalMesh* JointSource, float JointScale, float JointLift, const FString& MaterialFolder);

	/** Text dump of a skinned mesh: bones with parents and component-space positions, material slots, sockets. */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static FString DumpMesh(class USkeletalMesh* Mesh);
	/** Length, root travel, and height of a bone over a clip, sampled n times: x y z of the bone in component space. */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static FString DumpAnim(class UAnimSequence* Anim, class USkeletalMesh* Mesh, const FString& Bone, int32 N);
	/** Component-space track of a point fixed to a bone, sampled at 60 Hz: "x y z;x y z;..." */
	UFUNCTION(BlueprintCallable, Category = "Tianming")
	static FString TrackPoint(class UAnimSequence* Anim, const FString& Bone, FVector Offset);
};
