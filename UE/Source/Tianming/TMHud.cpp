#include "TMPC.h"
#include "TMBoss.h"
#include "TMFX.h"
#include "TMHero.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"

static const FLinearColor Paper(.93f, .88f, .78f), GoldC(1.f, .70f, .30f), InkC(.012f, .010f, .009f);
static FLinearColor Al(FLinearColor C, float A) { C.A *= A; return C; }
void STMHud::Construct(const FArguments& A) { PC = A._PC; SetVisibility(EVisibility::HitTestInvisible); SetCanTick(false); ForceVolatile(true); White = *FCoreStyle::Get().GetBrush("WhiteBrush"); F1 = FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir() / TEXT("Tianming/Fonts/Title.ttf")); F2 = FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir() / TEXT("Tianming/Fonts/Text.ttf")); }

/** drawing helpers in a 1080-line virtual screen */
struct FInk
{
	const FGeometry& G; FSlateWindowElementList& O; int32& L; float K; const FSlateBrush* W; const FString &F1, &F2; FVector2f S;
	void Box(FVector2f P, FVector2f Z, FLinearColor C) const { if (C.A > .003f && Z.X > 0 && Z.Y > 0) FSlateDrawElement::MakeBox(O, L++, G.ToPaintGeometry(Z * K, FSlateLayoutTransform(P * K)), W, ESlateDrawEffect::None, C); }
	void Text(const FString& T, FVector2f P, float Z, FLinearColor C, float Ax = 0, bool bTitle = false, int32 Sp = 0, float Sh = .75f) const
	{
		if (C.A < .01f || T.IsEmpty()) return; FSlateFontInfo F(bTitle ? F1 : F2, FMath::Max(1.f, Z * K * .92f)); F.LetterSpacing = Sp; const FVector2D M = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(T, F); FVector2f A = P * K; A.X -= M.X * Ax; A.Y -= M.Y * .5f; const float o = FMath::Max(1.f, Z * K * .03f);
		FSlateDrawElement::MakeText(O, L, G.ToPaintGeometry(G.GetLocalSize(), FSlateLayoutTransform(A + FVector2f(o, o))), T, F, ESlateDrawEffect::None, FLinearColor(0, 0, 0, C.A * Sh)); FSlateDrawElement::MakeText(O, L + 1, G.ToPaintGeometry(G.GetLocalSize(), FSlateLayoutTransform(A)), T, F, ESlateDrawEffect::None, C); L += 2;
	}
	void Fan(const TArray<FVector2f>& V, const TArray<FLinearColor>& C, const TArray<SlateIndex>& I) const { TArray<FSlateVertex> X; const FSlateRenderTransform T = G.ToPaintGeometry().GetAccumulatedRenderTransform(); for (int32 i = 0; i < V.Num(); ++i) X.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(T, V[i] * K, FVector2f(.5f, .5f), C[i].ToFColor(true))); FSlateDrawElement::MakeCustomVerts(O, L++, FSlateApplication::Get().GetRenderer()->GetResourceHandle(*W), X, I, nullptr, 0, 0); }
	void Arc(FVector2f P, float R0, float R1, float A0, float A1, FLinearColor C) const
	{
		if (C.A < .004f || FMath::Abs(A1 - A0) < .2f) return; TArray<FVector2f> V; TArray<FLinearColor> Q; TArray<SlateIndex> I; const int32 N = FMath::Max(3, int32(FMath::Abs(A1 - A0) / 6)); const float r[4] = { FMath::Max(0.f, R0 - .9f), R0, R1, R1 + .9f }; for (int32 i = 0; i <= N; ++i) { const float a = FMath::DegreesToRadians(FMath::Lerp(A0, A1, float(i) / N)); for (int32 k = 0; k < 4; ++k) { V.Add(P + FVector2f(FMath::Cos(a), FMath::Sin(a)) * r[k]); Q.Add(k == 0 || k == 3 ? Al(C, 0) : C); } if (i) { const int32 b = (i - 1) * 4; for (int32 k = 0; k < 3; ++k) for (int32 q : { b + k, b + k + 1, b + k + 4, b + k + 4, b + k + 1, b + k + 5 }) I.Add(q); } } Fan(V, Q, I);
	}
	void Grad(FVector2f P, FVector2f Z, FLinearColor A, FLinearColor B, FLinearColor C, FLinearColor D) const { Fan({ P, P + FVector2f(Z.X, 0), P + Z, P + FVector2f(0, Z.Y) }, { A, B, C, D }, { 0, 1, 2, 0, 2, 3 }); }
	/** thin bar with tapered ends, like a brush stroke */
	void Bar(FVector2f P, float Wd, float H, float V, float Lag, FLinearColor C, float A) const
	{
		auto Str = [&](float a, float b, FLinearColor Q, float h) { const float x0 = P.X + Wd * a, x1 = P.X + Wd * b; if (x1 - x0 < .5f) return; const float t = FMath::Min(h * 1.1f, (x1 - x0) * .5f), y = P.Y + (H - h) * .5f; Fan({ { x0, y + h * .5f }, { x0 + t, y }, { x1 - t, y }, { x1, y + h * .5f }, { x1 - t, y + h }, { x0 + t, y + h } }, { Q, Q, Q, Q, Q, Q }, { 0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5 }); };
		Str(-.006f, 1.006f, FLinearColor(0, 0, 0, .58f * A), H + 4); Str(0, 1, FLinearColor(.18f, .16f, .14f, .55f * A), H); Str(0, FMath::Clamp(Lag, 0.f, 1.f), FLinearColor(.80f, .30f, .12f, .75f * A), H); Str(0, FMath::Clamp(V, 0.f, 1.f), Al(C, A), H); Str(0, FMath::Clamp(V, 0.f, 1.f), FLinearColor(1, 1, 1, .16f * A), H * .35f);
	}
};

int32 STMHud::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& O, int32 L, const FWidgetStyle&, bool) const
{
	const ATMPC* P = PC.Get(); if (!P || !P->Hero || !P->Boss) return L; const FVector2f Sz(G.GetLocalSize()); const float K = Sz.Y / 1080.f; FInk D{ G, O, L, K, &White, F1, F2, Sz / K }; const float Wd = D.S.X, Ht = 1080, Cx = Wd * .5f; const ATMHero* H = P->Hero; const ATMBoss* B = P->Boss; const float A = P->HudA, RT = P->ST;
	if (A > .01f)
	{
		// fighter: life, spirit, breath
		const float x = 92, y = Ht - 150; D.Arc({ x + 6, y + 27 }, 0, 47, 0, 360, FLinearColor(0, 0, 0, .55f * A)); D.Arc({ x + 6, y + 27 }, 44, 47, 0, 360, Al(GoldC, .55f * A)); D.Text(TEXT("猴"), { x + 6, y + 25 }, 46, Al(Paper, .92f * A), .5f, true);
		D.Bar({ x + 66, y }, 400, 11, H->HP / H->MaxHP, P->HpLag, FLinearColor(.86f, .84f, .78f), A); D.Bar({ x + 66, y + 23 }, 290, 7, H->Mana / 100, 0, FLinearColor(.16f, .42f, .78f), A); D.Bar({ x + 66, y + 41 }, 330, 6, H->Stam / 100, 0, H->Stam < 15 ? FLinearColor(.8f, .2f, .08f) : FLinearColor(.86f, .62f, .16f), A);
		// staff focus: four beads on a ring
		const FVector2f C(Wd - 150, Ht - 148); D.Arc(C, 0, 60, 0, 360, FLinearColor(0, 0, 0, .50f * A)); D.Arc(C, 55, 58, 0, 360, FLinearColor(.5f, .42f, .3f, .5f * A)); for (int32 i = 0; i < 4; ++i) { const float a0 = -90 + i * 90 + 7, v = FMath::Clamp(H->Focus - i, 0.f, 1.f); D.Arc(C, 45, 52, a0, a0 + 76, FLinearColor(.2f, .17f, .13f, .7f * A)); D.Arc(C, 45, 52, a0, a0 + 76 * v, Al(v >= 1 ? FLinearColor(1, .74f, .30f) : FLinearColor(.70f, .52f, .26f), A)); } D.Text(TEXT("棍"), C + FVector2f(0, -2), 44, Al(H->Focus >= 1 ? GoldC : Paper, .95f * A), .5f, true);
		auto Slot = [&](FVector2f Q, const TCHAR* T, const TCHAR* Key, float Cd, float Mx, bool bOk, const FString& N) { D.Arc(Q, 0, 33, 0, 360, FLinearColor(0, 0, 0, .55f * A)); D.Arc(Q, 31, 33, 0, 360, Al(bOk && Cd <= 0 ? GoldC : FLinearColor(.4f, .36f, .3f), .7f * A)); D.Text(T, Q + FVector2f(0, -1), 30, Al(bOk && Cd <= 0 ? Paper : FLinearColor(.42f, .39f, .35f), A), .5f, true); if (Cd > 0) D.Arc(Q, 27, 30, -90, -90 + 360 * (1 - Cd / Mx), Al(GoldC, .8f * A)); D.Text(Key, Q + FVector2f(0, 47), 17, Al(Paper, .6f * A), .5f); if (!N.IsEmpty()) D.Text(N, Q + FVector2f(26, 22), 22, Al(Paper, A), .5f); };
		Slot(C + FVector2f(-120, -26), TEXT("定"), TEXT("1"), H->SpellCd, 22, H->Mana >= 30, TEXT("")); Slot(C + FVector2f(-120, 62 - 8), TEXT("身"), TEXT("2"), H->CloneCd, 45, H->Mana >= 45, TEXT("")); Slot(C + FVector2f(-206, 14), TEXT("葫"), TEXT("R"), 0, 1, H->Gourd > 0, FString::FromInt(H->Gourd));
		if (!B->bDead) { const float w = 820, bx = Cx - w / 2, by = Ht - 108; D.Text(TEXT("避 水 金 睛 獸"), { Cx, by - 32 }, 34, Al(Paper, A), .5f, true, 60); D.Bar({ bx, by }, w, 11, B->HP / B->MaxHP, P->BossLag, FLinearColor(.80f, .76f, .68f), A); D.Bar({ bx + w * .5f * (1 - B->Poise / B->MaxPoise), by + 18 }, w * B->Poise / B->MaxPoise, 3.5f, 1, 0, FLinearColor(.85f, .55f, .18f), A * .85f); }
		if (P->bLock && !B->bDead) { FVector2D S2; if (P->ProjectWorldLocationToScreen(B->Point("spine_03"), S2)) { int32 vx, vy; P->GetViewportSize(vx, vy); const FVector2f Q(S2.X * Wd / FMath::Max(1, vx), S2.Y * Ht / FMath::Max(1, vy)); D.Arc(Q, 0, 3.4f, 0, 360, FLinearColor(1, 1, 1, .9f * A)); D.Arc(Q, 8, 9.2f, 0, 360, FLinearColor(1, 1, 1, .35f * A)); } }
		if (RT < 16 && P->Tries == 0) { const float a = A * FMath::Clamp(16 - RT, 0.f, 1.f) * .82f; const TCHAR* T[] = { TEXT("左键  轻棍连击"), TEXT("右键长按  蓄力劈棍"), TEXT("空格  闪身（临击识破）"), TEXT("1  定身法    2  身外身"), TEXT("R  饮葫芦    Q  锁定"), TEXT("Shift  疾跑    Ctrl  跳跃") }; for (int32 i = 0; i < 6; ++i) D.Text(T[i], { 72, 92.f + i * 31 }, 20, Al(Paper, a)); }
	}
	if (P->ToastT > 0) { const float t = 1.5f - P->ToastT, a = FMath::Clamp(t * 8, 0.f, 1.f) * FMath::Clamp(P->ToastT * 2.2f, 0.f, 1.f); D.Text(P->ToastS, { Cx, 300 }, 92 + 26 * FMath::Exp(-t * 9), Al(GoldC, a), .5f, true, 160); }
	const float Bh = 118 * P->Bars; D.Box({ 0, 0 }, { Wd, Bh }, FLinearColor::Black); D.Box({ 0, Ht - Bh }, { Wd, Bh + 2 }, FLinearColor::Black);
	if (P->CardT < P->CardLen) { const float t = P->CardT, a = FMath::Clamp((t - .3f) * 1.3f, 0.f, 1.f) * FMath::Clamp((P->CardLen - t) * 1.6f, 0.f, 1.f); const float Cy = P->State == ETMState::Intro && P->CardA.Len() > 3 ? 250 : 0; D.Grad({ 0, 360 + Cy }, { Wd, 170 }, FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, .45f * a), FLinearColor(0, 0, 0, .45f * a)); D.Grad({ 0, 530 + Cy }, { Wd, 170 }, FLinearColor(0, 0, 0, .45f * a), FLinearColor(0, 0, 0, .45f * a), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0)); D.Text(P->CardA, { Cx, 505 + Cy }, 118, Al(Paper, a), .5f, true, 90 + int32(t * 14)); const float lw = 260 * FMath::Clamp((t - .6f) * 1.2f, 0.f, 1.f); D.Box({ Cx - lw, 592 + Cy }, { lw * 2, 1.6f }, Al(GoldC, .7f * a)); D.Text(P->CardB, { Cx, 626 + Cy }, 25, Al(Paper, .85f * a), .5f, false, 120); }
	if (P->State == ETMState::Title) { const float a = FMath::Clamp((RT - .8f) * .7f, 0.f, 1.f); D.Grad({ 0, 0 }, { Wd * .62f, Ht }, FLinearColor(0, 0, 0, .62f), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, .62f)); D.Text(TEXT("天命"), { 170, 420 }, 200, Al(Paper, a), 0, true, 40); D.Box({ 182, 572 }, { 430 * a, 2 }, Al(GoldC, .8f * a)); D.Text(TEXT("黑 風 山   ·   致敬《黑神话：悟空》的非官方演示"), { 182, 612 }, 22, Al(Paper, .86f * a)); D.Text(TEXT("按  回车  或  鼠标左键  开始"), { 182, 720 }, 30, Al(GoldC, a * (.62f + .38f * FMath::Sin(RT * 2.6f)))); D.Text(TEXT("WASD 移动   左键 轻棍   右键长按 蓄力   空格 闪身   1 定身   2 身外身   R 葫芦   Q 锁定   Esc 暂停"), { 182, Ht - 160 }, 19, Al(Paper, .62f * a)); }
	if (P->State == ETMState::Intro) D.Text(TEXT("回车 跳过"), { Wd - 80, Ht - 58 }, 18, Al(Paper, .45f), 1); if (P->State == ETMState::Won && RT > 9) D.Text(TEXT("回车  返回标题"), { Cx, Ht - 60 }, 24, Al(Paper, .7f), .5f);
	if (P->Black > .003f) D.Box({ 0, 0 }, { Wd, Ht + 2 }, FLinearColor(0, 0, 0, P->Black)); if (P->bPaused) { D.Box({ 0, 0 }, { Wd, Ht + 2 }, FLinearColor(0, 0, 0, .6f)); D.Text(TEXT("暂 停"), { Cx, 480 }, 110, Paper, .5f, true, 80); D.Text(TEXT("Esc  继续          Q  退出"), { Cx, 610 }, 28, Al(Paper, .8f), .5f); } return L;
}
