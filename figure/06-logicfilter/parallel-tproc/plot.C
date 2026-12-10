#include "../../pdf_output.hxx"
#include <TGraph.h>
#include <TLegend.h>
#include <TStyle.h>
#include <fstream>
#include <sstream>
#include <string>

void plot() {
  TGraph one_gpu, two_gpus;
  std::ifstream source("data/results.csv");
  std::string line;
  if (!std::getline(source, line))
    throw std::runtime_error("Missing parallel measurements");
  while (std::getline(source, line)) {
    std::istringstream row(line);
    std::string gpu_count, process_count, rate;
    if (!std::getline(row, gpu_count, ',') || !std::getline(row, process_count, ',') ||
        !std::getline(row, rate, ','))
      throw std::runtime_error("Incomplete parallel measurement");
    if (gpu_count != "1" && gpu_count != "2")
      throw std::runtime_error("Unexpected GPU count");
    auto& graph = gpu_count == "1" ? one_gpu : two_gpus;
    graph.SetPoint(graph.GetN(), std::stoi(process_count), std::stod(rate));
  }
  if (one_gpu.GetN() != 5 || two_gpus.GetN() != 5)
    throw std::runtime_error("Expected five cases per GPU count");

  gStyle->SetLineWidth(3);
  gStyle->SetFrameLineWidth(3);
  gStyle->SetPaperSize(20, 15);
  TCanvas canvas("parallel_tproc", "", 800, 600);
  canvas.SetCanvasSize(800, 600);
  canvas.SetMargin(.13, .04, .13, .05);
  auto* frame = canvas.DrawFrame(0, 0, 10.5, 3500);
  frame->SetTitle(";Number of LogicFilter processes;Sum of processing rates (MB/s)");
  frame->GetXaxis()->SetNdivisions(510);
  frame->GetXaxis()->SetTitleOffset(1.2);
  frame->GetYaxis()->SetTitleOffset(1.35);
  one_gpu.SetMarkerStyle(20);
  two_gpus.SetMarkerStyle(21);
  one_gpu.SetLineColor(kBlue+2);
  one_gpu.SetMarkerColor(kBlue+2);
  two_gpus.SetLineColor(kRed+1);
  two_gpus.SetMarkerColor(kRed+1);
  one_gpu.SetLineWidth(3);
  two_gpus.SetLineWidth(3);
  one_gpu.Draw("LP SAME");
  two_gpus.Draw("LP SAME");
  TLegend legend(.17, .73, .40, .91);
  legend.SetTextSize(.036);
  legend.SetBorderSize(0);
  legend.AddEntry(&one_gpu, "1 GPU", "lp");
  legend.AddEntry(&two_gpus, "2 GPUs", "lp");
  legend.Draw();
  save_figure_pdf(canvas, "parallel-tproc.pdf");
}
