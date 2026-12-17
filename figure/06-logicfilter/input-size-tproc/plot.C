#include "../../pdf_output.hxx"
#include <TF1.h>
#include <TGraph.h>
#include <TLegend.h>
#include <TStyle.h>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>

void plot() {
  TGraph cpu, cpu_fused, gpu;
  const std::unordered_map<std::string, TGraph*> graphs{
      {"cpu-baseline", &cpu}, {"cpu-fused", &cpu_fused}, {"gpu-fused", &gpu}};
  std::ifstream source("data/plot-points.csv");
  std::string line;
  if (!std::getline(source, line))
    throw std::runtime_error("Missing input-size measurements");
  while (std::getline(source, line)) {
    std::istringstream row(line);
    std::string variant, input, time;
    if (!std::getline(row, variant, ',') || !std::getline(row, input, ',') ||
        !std::getline(row, time))
      throw std::runtime_error("Incomplete input-size record");
    auto& graph = *graphs.at(variant);
    graph.SetPoint(graph.GetN(), std::stod(input), std::stod(time));
  }
  if (cpu.GetN() != 100000 || cpu_fused.GetN() != 100000 || gpu.GetN() != 100000)
    throw std::runtime_error("Expected 100000 TF per implementation");

  gStyle->SetLineWidth(3);
  gStyle->SetFrameLineWidth(3);
  gStyle->SetPaperSize(20, 15);
  TCanvas canvas("input_size_tproc", "", 800, 600);
  canvas.SetCanvasSize(800, 600);
  canvas.SetMargin(.13, .04, .13, .05);
  auto* frame = canvas.DrawFrame(0, 0, 1.3, 8);
  frame->SetTitle(";LogicFilter input size (MB/TF);T_{proc} (ms/TF)");
  frame->GetXaxis()->SetTitleOffset(1.2);
  frame->GetYaxis()->SetTitleOffset(1.35);

  TLegend legend(.56, .31, .93, .49);
  legend.SetBorderSize(0);
  legend.SetTextSize(.034);
  TGraph* series[]{&cpu, &cpu_fused, &gpu};
  const char* names[]{"Implementation A", "Implementation B", "Implementation D"};
  const Color_t colors[]{kBlue+2, kGreen+3, kRed+1};
  TF1 cpu_fit("cpu_fit", "pol1", 0, 1.3);
  TF1 cpu_fused_fit("cpu_fused_fit", "pol1", 0, 1.3);
  TF1 gpu_fit("gpu_fit", "pol1", 0, 1.3);
  TF1* fits[]{&cpu_fit, &cpu_fused_fit, &gpu_fit};
  for (int i = 0; i < 3; ++i) {
    auto& graph = *series[i];
    graph.SetMarkerStyle(20);
    graph.SetMarkerSize(.18);
    graph.SetMarkerColorAlpha(colors[i], .20);
    graph.SetLineColor(colors[i]);
    graph.Draw("P SAME");
    // Without the R option, the fit includes points beyond the display range.
    if (graph.Fit(fits[i], "QN") != 0)
      throw std::runtime_error("Input-size fit failed");
    fits[i]->SetLineColor(colors[i]);
    fits[i]->SetLineWidth(3);
    legend.AddEntry(&graph, names[i], "lp");
    std::cout << names[i] << ": " << fits[i]->GetParameter(0) << " + "
              << fits[i]->GetParameter(1) << " x\n";
  }
  for (auto* fit : fits)
    fit->Draw("SAME");
  legend.Draw();
  save_figure_pdf(canvas, "input-time-tproc.pdf");
}
