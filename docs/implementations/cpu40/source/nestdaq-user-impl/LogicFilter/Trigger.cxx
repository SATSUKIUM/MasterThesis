/*
 *
 *
 */

#include <cstring>
#include <iostream>
#include <iomanip>
#include <vector>
#include <map>
#include <limits>
#include <stdexcept>
#include <memory>

#include <string.h>
#include <assert.h>

#include <bitset> // for std::bitset, debugging print

#include "UnpackTdc.h"
#include "SubTimeFrameHeader.h"
#include "TriggerMap.cxx"
#include "SignalParser.h"
#include "PackedSubTR.h"
#include "MarkIndex.h"


struct HBFIndex {
	int msg_index;
	uint32_t timeFrameId;
	uint32_t femType;
	uint32_t femId;
	unsigned char* data;
	int size;
};


class Trigger
{
public:
	explicit Trigger(subtr::Mode mode = subtr::Mode::Legacy);
	virtual ~Trigger();
	void InitParam();
	bool SetTimeRegion(int);
	bool SetSubTimeRegion(int, const std::map<uint32_t, uint32_t>&); // subTimeRegionSize, nEntryInSubTimeRegion
	void CleanUpTimeRegion();
	void ResetRegions(const std::map<uint32_t,uint32_t>&);
	void CleanUpSubTimeRegion(const std::map<uint32_t, uint32_t>& nEntryInSubTimeRegion);
	uint32_t *GetTimeRegion();
	uint32_t GetTimeRegionSize();
	void Entry(uint32_t, int, int); // fem, ch, offset
	void Entry(uint32_t, int, int, uint32_t, uint32_t); // fem, ch, offset, leftwidth, rightwidth
	bool EntryTo(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, int); // group_id, subgroup_id, iSubTimeRegion, fem, ch, offset
	bool EntryTo(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, int, uint32_t, uint32_t); // group_id, subgroup_id, iSubTimeRegion, fem, ch, offset,
	void ClearEntry();
	bool CheckEntryFEM(uint32_t);
	void EnableIndexedMark(bool pairTicks = false); // call after SetSubTimeRegion
	void Mark(unsigned char *, int, int, uint32_t);
	void ScanSubTRandMarkMainTR();
	std::vector<uint32_t> *Scan();
	std::vector<uint32_t> *Exec(std::vector<struct HBFIndex> &);
	void SetMarkLen(int val) {fMarkLen = val;};
	int GetMarkLen() {return fMarkLen;};
	//void SetLogic(int);
	void MakeTable(std::string &);
	void SetfnEntryInSubTimeRegion(const std::map<uint32_t, uint32_t>& nEntryInSubTimeRegion);
protected:
private:
	struct Destination {
		uint32_t bit, region, left, right;
		int delay;
	};
	MarkIndex<Destination> fMarkIndex;
	bool fPairTicks = false;
	void MarkIndexed(const uint64_t*, size_t, uint32_t, uint32_t);
	subtr::Mode fMode;
	std::vector<uint64_t> fTouched;
	bool fHasDirect=false;
	template<class F> void ForTouched(F fn) const {
		for (size_t i=0; i<fTouched.size(); ++i) {
			uint64_t bits=fTouched[i];
			while (bits) {
				fn(uint32_t(64*i+__builtin_ctzll(bits)));
				bits &= bits-1;
			}
		}
	}
	template<bool Track> void MarkImpl(unsigned char*,int,int,uint32_t);
	template<bool ScanEdges, bool Skip, bool Sparse> void DirectPass();
	std::vector<subtr::Plan> fPlans;
	//std::vector<struct CoinCh> fEntry;
	std::map< uint32_t, std::vector<int> > fEntryCh;
	std::map< uint32_t, std::vector<int> > fEntryChDelay;
	std::map< uint32_t, std::vector<uint32_t> > fEntryChBit;
	std::map< uint32_t, std::vector<uint32_t> > fEntryChLeftWidth; // [T - leftwidth, T + rightwidth]
	std::map< uint32_t, std::vector<uint32_t> > fEntryChRightWidth; // [T - leftwidth, T + rightwidth]
	std::map<std::pair<uint32_t, uint32_t>, int> fEntryCounts; // key: (gp_id, subgp_id), value: count of entry
	std::map< uint32_t, std::vector<uint32_t> > fEntryChiSubTimeRegion; // key: fem, value: list of iSubTimeRegion
	std::map< uint32_t, uint32_t > fiSubTimeRegionMainTimeRegion; // key: iSubTimeRegion, value: iMainTimeRegion

	std::map< uint32_t, uint32_t> fNEntryInSubTimeRegion_Trigger; // key: iSubTimeRegion, value: nEntryInSubTimeRegion

	int fEntryCounts_old = 0;
	uint32_t fEntryMask = 0;

	int fNentry = 0;
	uint32_t fTimeRegionSize; // size of main TimeRegion
	uint32_t *fTimeRegion = nullptr; // main TimeRegion
	uint32_t fSubTimeRegionSize; // size of each SubTimeRegion
	std::vector<std::unique_ptr<uint32_t[]>> fSubTimeRegions;
	//int fMarkCount = 0;
	//uint32_t fMarkMask = 0;
	std::vector<uint32_t> fHits;
	int fMarkLen = 5;

	TriggerMap fTMap;
};

Trigger::Trigger(subtr::Mode mode) : fMode(mode)
{
	return;
}

Trigger::~Trigger()
{
	if (fTimeRegion != nullptr) {
		delete[] fTimeRegion;
		fTimeRegion = nullptr;
	}

	return;
}

void Trigger::SetfnEntryInSubTimeRegion(const std::map<uint32_t, uint32_t>& fNEntryInSubTimeRegion_LogicFilter){
	fNEntryInSubTimeRegion_Trigger = fNEntryInSubTimeRegion_LogicFilter;
}

//void Trigger::SetLogic(int nsignal, std::string formula)
void Trigger::MakeTable(std::string & formula)
{
	fTMap.MakeTable(formula);
	return;
}

void Trigger::InitParam()
{
	//fMarkCount = 0;
	//fMarkMask = 0;
	fHits.clear();
	fHits.resize(0);
	if (fTimeRegion != nullptr) {
		memset(fTimeRegion, 0, fTimeRegionSize * sizeof(uint32_t));
	}

	return;
}

bool Trigger::SetTimeRegion(int size)
{
	fTimeRegionSize = size;
	if (fTimeRegion != nullptr) {
		delete[] fTimeRegion;
		fTimeRegion = nullptr;
	}
	fTimeRegion = new uint32_t[size];
	if (fMode==subtr::Mode::Sparse16) {
		fTouched.assign((size+63u)/64,0);
		CleanUpTimeRegion();
	}

	return true;
}

bool Trigger::SetSubTimeRegion(int subTimeRegionSize, const std::map<uint32_t, uint32_t>& nEntryInSubTimeRegion){
	fMarkIndex.rows.clear();
	assert(fSubTimeRegions.empty()); // this function called only once

	if (subtr::fast16(fMode) && uint32_t(subTimeRegionSize)!=fTimeRegionSize)
		throw std::invalid_argument("direct LUT requires equal region lengths");
	fSubTimeRegionSize = subTimeRegionSize;
	if (fMode != subtr::Mode::Legacy) {
		subtr::Layout layout(fMode, nEntryInSubTimeRegion, fiSubTimeRegionMainTimeRegion);
		fPlans = std::move(layout.plans);
		for (auto& [fem, indices] : fEntryChiSubTimeRegion) {
			auto& bits = fEntryChBit.at(fem);
			for (size_t i = 0; i < indices.size(); ++i) {
				if (indices[i] == UINT32_MAX) { fHasDirect=true; continue; }
				auto slot = layout.slots.at(indices[i]);
				indices[i] = slot.index;
				bits[i] <<= slot.offset;
			}
		}
		for (size_t i = 0; i < fPlans.size(); ++i)
			fSubTimeRegions.emplace_back(std::make_unique<uint32_t[]>(subTimeRegionSize));
		CleanUpSubTimeRegion(nEntryInSubTimeRegion);
		return true;
	}
	fSubTimeRegions.resize(nEntryInSubTimeRegion.size());
	for(const auto &p : nEntryInSubTimeRegion){
		uint32_t iSubTimeRegion = p.first;
		uint32_t nEntryInSubTimeRegion = p.second;
		#if 0
		std::cout << "#D SubTimeRegion " << iSubTimeRegion << " has " << nEntryInSubTimeRegion << " entries." << std::endl;
		#endif
		uint32_t initialValue = (uint32_t(1u) << nEntryInSubTimeRegion) - uint32_t(1u); // nEntryInSubTimeRegion個の下位ビットが立っている値

		auto subTimeRegion = std::make_unique<uint32_t[]>(subTimeRegionSize);
		for( uint32_t i = 0 ; i < subTimeRegionSize ; i++) {
			subTimeRegion[i] = initialValue;
		}
		fSubTimeRegions[iSubTimeRegion] = std::move(subTimeRegion);
	}

	return true;

} // bool Trigger::SetSubTimeRegion(int subTimeRegionSize, const std::map<uint32_t, uint32_t>& nEntryInSubTimeRegion)

// Clear both regions together so both see the previous HBF's touched set.
void Trigger::ResetRegions(const std::map<uint32_t,uint32_t>& counts)
{
	if (fMode==subtr::Mode::Sparse16) {
		ForTouched([&](uint32_t t) {
			fTimeRegion[t]=0;
			for (size_t i=0; i<fPlans.size(); ++i)
				fSubTimeRegions[i][t]=fPlans[i].initial;
		});
		std::fill(fTouched.begin(),fTouched.end(),0);
	} else {
		CleanUpTimeRegion();
		CleanUpSubTimeRegion(counts);
	}
}

void Trigger::CleanUpTimeRegion()
{
	for (uint32_t i = 0 ; i < fTimeRegionSize ; i++) fTimeRegion[i] = 0;
	return;
}

void Trigger::CleanUpSubTimeRegion(const std::map<uint32_t, uint32_t>& nEntryInSubTimeRegion)
{
	if (fMode != subtr::Mode::Legacy) {
		for (size_t i = 0; i < fPlans.size(); ++i)
			std::fill_n(fSubTimeRegions[i].get(), fSubTimeRegionSize, fPlans[i].initial);
		return;
	}
	for(const auto &p : nEntryInSubTimeRegion){
		uint32_t iSubTimeRegion = p.first;
		uint32_t nInSubTimeRegion = p.second;
		uint32_t initialValue = (uint32_t(1u) << nInSubTimeRegion) - uint32_t(1u); // nInSubTimeRegion個の下位ビットが立っている値
		for(uint32_t i=0; i < fSubTimeRegionSize; i++){
			fSubTimeRegions[iSubTimeRegion][i] = initialValue;
		}
	}
	return;
} // void Trigger::CleanUpSubTimeRegion(const std::map<uint32_t, uint32_t>& nEntryInSubTimeRegion)

uint32_t *Trigger::GetTimeRegion()
{
	return fTimeRegion;
}

uint32_t Trigger::GetTimeRegionSize()
{
	return fTimeRegionSize;
}


//if (Trig::CheckEntryFEM(lsubtimeframe.femId)) Trig::Mark(pdata);

#if 0
void Trigger::Entry(uint64_t fem, int ch)
{
	bool match = false;
	for (auto ent ; fEntry) {
		if (ent.femId == fem) {
			fEntry.Ch.emplace_back(ch);
			match = true;
			fNentry++;
		}
	} 
	if (match) {
		struct CoinCh newentry;
		newentry.fenId = fem;
		newentry.Ch.emplace_back(ch);
		fEntry.emplace_back(newentry);
		fNentry++;
	}

	return;
}

bool Trigger::CheckEntryFEM(uint64_t fem)
{
	bool rval = false;
	for (auto ent ; fEntry) if (ent.femId == fem) rval = true;
	return rval;
}

#endif

void Trigger::Entry(uint32_t fem, int ch, int offset)
{
	fMarkIndex.rows.clear();
	fEntryChiSubTimeRegion[fem].push_back(UINT32_MAX);

	fEntryCh[fem].emplace_back(ch);
	fEntryChDelay[fem].emplace_back(offset);
	fEntryChBit[fem].emplace_back(0x0000001 << fEntryCounts_old);
	fEntryChLeftWidth[fem].emplace_back(fMarkLen / 2); // if mq-param give a signal(fem, ch, offset) with 3 parameters, leftwidth and rightwidth are set to default value (MarkLen / 2)
	fEntryChRightWidth[fem].emplace_back(fMarkLen / 2); // if mq-param give a signal(fem, ch, offset) with 3 parameters, leftwidth and rightwidth are set to default value (MarkLen / 2)
	fEntryMask |= 0x00000001 << fEntryCounts_old;
	fEntryCounts_old++;

	#if 0
	std::cout << "#D Trig Entry : Module: " << fem << " Ch: " << ch << std::endl;
	#endif
	if (static_cast<unsigned int>(fEntryCounts_old) > (sizeof(uint32_t) * 8)) {
		std::cerr << "Entry Ch. exceed " << sizeof(uint32_t) * 8<< std::endl;
	}
	assert(fEntryCounts_old <= static_cast<int>(sizeof(uint32_t) * 8));

	return;
}

bool Trigger::EntryTo(uint32_t group_id, uint32_t subgroup_id, uint32_t iSubTimeRegion, uint32_t fem, uint32_t ch, int offset)
{
	fMarkIndex.rows.clear();
	constexpr int bitCount = std::numeric_limits<uint32_t>::digits;
	if(group_id >= bitCount) return false;
	if(subgroup_id != SignalParser::NO_SUBGROUP){
		auto entry = fEntryCounts.find(std::make_pair(group_id, subgroup_id));
		// SetSubTimeRegion/CleanUpSubTimeRegion also shift by the entry count.
		if(entry != fEntryCounts.end() && entry->second >= bitCount - 1) return false;
	}

	fEntryCh[fem].emplace_back(ch);
	fEntryChDelay[fem].emplace_back(offset);
	if(subgroup_id == SignalParser::NO_SUBGROUP){
		fEntryChBit[fem].emplace_back(uint32_t(1u) << group_id);
	}
	else{
		fEntryChBit[fem].emplace_back(uint32_t(1u) << fEntryCounts[std::make_pair(group_id, subgroup_id)]++);
	}

	fEntryChLeftWidth[fem].emplace_back(fMarkLen / 2);
	fEntryChRightWidth[fem].emplace_back(fMarkLen / 2);
	
	if(subgroup_id == SignalParser::NO_SUBGROUP){
		fEntryChiSubTimeRegion[fem].emplace_back(UINT32_MAX); // なにか入れておかないと他のエントリーとずれてしまうので、とりあえず。
	}
	else{
		fEntryChiSubTimeRegion[fem].emplace_back(iSubTimeRegion);
	}

	if(iSubTimeRegion != UINT32_MAX) fiSubTimeRegionMainTimeRegion[iSubTimeRegion] = uint32_t(1u) << group_id;
	if(subgroup_id == SignalParser::NO_SUBGROUP){
		std::cout << "[Trigger::EntryTo] This signal (group_id=" << group_id << ", subgroup_id=NO_SUBGROUP) is assigned to MainTimeRegion bit " << std::bitset<32>(fEntryChBit[fem].back()) << std::endl;
	}
	else{
		std::cout << "[Trigger::EntryTo] This signal (group_id=" << group_id << ", subgroup_id=" << subgroup_id << ") is assigned to SubTimeRegion " << iSubTimeRegion << " and its bit " << std::bitset<32>(fEntryChBit[fem].back()) << ". And to be assigned to MainTimeRegion bit " << std::bitset<32>(fiSubTimeRegionMainTimeRegion[iSubTimeRegion]) << std::endl;
	}

	fEntryMask |= uint32_t(1u) << group_id;
	
	return true;
} // bool Trigger::EntryTo(uint32_t group_id, uint32_t subgroup_id, uint32_t iSubTimeRegion, uint32_t fem, uint32_t ch, int offset)

void Trigger::ClearEntry()
{
	fMarkIndex.rows.clear();
	fEntryCh.clear();
	fEntryChDelay.clear();
	fEntryChBit.clear();
	fEntryMask = 0x00000000;
	fEntryCounts.clear();
	fEntryChLeftWidth.clear();
	fEntryChRightWidth.clear();
	fEntryChiSubTimeRegion.clear();

	return;
}

bool Trigger::CheckEntryFEM(uint32_t fem)
{
	bool rval = false;
	if (fEntryCh.count(fem) >= 1) rval = true;
	return rval;
}

void Trigger::EnableIndexedMark(bool pairTicks)
{
	fPairTicks = pairTicks;
	MarkIndex<Destination> index;
	for (const auto& [fem, channels] : fEntryCh) {
		auto& row = index.rows[fem];
		for (size_t i=0; i<channels.size(); ++i) {
			unsigned ch=channels[i];
			if (ch>=row.size()) continue; // unreachable in all supported formats
			row[ch].push_back({fEntryChBit.at(fem).at(i), fEntryChiSubTimeRegion.at(fem).at(i),
			                   fEntryChLeftWidth.at(fem).at(i), fEntryChRightWidth.at(fem).at(i),
			                   fEntryChDelay.at(fem).at(i)});
		}
	}
	fMarkIndex=std::move(index);
}

void Trigger::MarkIndexed(const uint64_t* words, size_t count, uint32_t fem, uint32_t type)
{
	auto apply=[&](const Destination& d, uint32_t tick) {
		uint32_t hit=tick+d.delay;
		// Preserve the existing format-specific end-of-HBF test.
		auto margin=type==SubTimeFrame::TDC64H_V3 ? d.right : d.left;
		if (hit>=fTimeRegionSize-margin || hit>=fTimeRegionSize) return;
		uint32_t first=hit-std::min(hit,d.left);
		uint32_t last=hit+std::min(d.right,fTimeRegionSize-1-hit);
		bool sub=d.region!=UINT32_MAX;
		auto* dst=sub ? fSubTimeRegions[d.region].get() : fTimeRegion;
		if (fPairTicks && fMode==subtr::Mode::Direct16 && last-first==30) {
			// Adjacent ticks may start at an unaligned address.
			const uint64_t pair=uint64_t(d.bit)*0x100000001ULL;
			for (uint32_t t=first; t<last; t+=2) {
				uint64_t v;
				std::memcpy(&v,dst+t,sizeof v);
				v=sub ? (v & ~pair) : (v | pair);
				std::memcpy(dst+t,&v,sizeof v);
			}
			if (sub) dst[last] &= ~d.bit;
			else dst[last] |= d.bit;
			return;
		}
		for (uint32_t t=first; t<=last; ++t) {
			if (fMode==subtr::Mode::Sparse16) fTouched[t/64] |= uint64_t{1}<<(t%64);
			if (sub) dst[t] &= ~d.bit;
			else dst[t] |= d.bit;
		}
	};
	// Dispatch once per FEM block, not once per word.
	if (type==SubTimeFrame::TDC64H) {
		fMarkIndex.visit(fem,words,count,[](uint64_t raw,unsigned& ch,unsigned& t) {
			TDC64H::tdc64 d;
			if (TDC64H::Unpack(raw,&d)!=TDC64H::T_TDC) return false;
			ch=d.ch;
			t=d.tdc4n;
			return true;
		},apply);
		return;
	}
	if (type==SubTimeFrame::TDC64L) {
		fMarkIndex.visit(fem,words,count,[](uint64_t raw,unsigned& ch,unsigned& t) {
			TDC64L::tdc64 d;
			if (TDC64L::Unpack(raw,&d)!=TDC64L::T_TDC) return false;
			ch=d.ch;
			t=d.tdc4n;
			return true;
		},apply);
		return;
	}
	if (type==SubTimeFrame::TDC64H_V3) {
		fMarkIndex.visit(fem,words,count,[](uint64_t raw,unsigned& ch,unsigned& t) {
			TDC64H_V3::tdc64 d;
			if (TDC64H_V3::Unpack(raw,&d)!=TDC64H_V3::T_TDC) return false;
			ch=d.ch;
			t=d.tdc4n;
			return true;
		},apply);
		return;
	}
	if (type==SubTimeFrame::TDC64L_V3) {
		fMarkIndex.visit(fem,words,count,[](uint64_t raw,unsigned& ch,unsigned& t) {
			TDC64L_V3::tdc64 d;
			if (TDC64L_V3::Unpack(raw,&d)!=TDC64L_V3::T_TDC) return false;
			ch=d.ch;
			t=d.tdc4n;
			return true;
		},apply);
		return;
	}
}

void Trigger::Mark(unsigned char *pdata, int len, int fem, uint32_t type)
{
	if (!fMarkIndex.rows.empty()) {
		if (len>0) MarkIndexed(reinterpret_cast<const uint64_t*>(pdata),len/sizeof(uint64_t),fem,type);
		return;
	}
	if (fMode==subtr::Mode::Sparse16) MarkImpl<true>(pdata,len,fem,type);
	else MarkImpl<false>(pdata,len,fem,type);
}

template<bool Track>
void Trigger::MarkImpl(unsigned char *pdata, int len, int fem, uint32_t type)
{
	if (fEntryCh.count(fem) >= 1) {
		uint64_t *tdcval;
		tdcval = reinterpret_cast<uint64_t *>(pdata);

		for (unsigned int i = 0 ; i < fEntryCh[fem].size() ; i++) {
			int ch = fEntryCh[fem][i];
			int delay = fEntryChDelay[fem][i];
			uint32_t leftwidth = fEntryChLeftWidth[fem][i];
			uint32_t rightwidth = fEntryChRightWidth[fem][i];
			uint32_t markbit = fEntryChBit[fem][i];
			uint32_t iSubTimeRegion = fEntryChiSubTimeRegion[fem][i];
			bool isMemberOfSubGroup = (iSubTimeRegion != UINT32_MAX); // true for member of subgroup, false for not of subgroup

			#if 0
			std::cout << "#DD Trigger::Mark " 
				<< " FEM: " << std::hex << fem
				<< " Ch: " << std::dec << ch
				<< " MarkBit: " << markbit << std::endl;
			#endif

			for (unsigned int j = 0 ; j < (len / sizeof(uint64_t)) ; j++) {

				if (type == SubTimeFrame::TDC64H) {
					struct TDC64H::tdc64 tdc;
					if (TDC64H::Unpack(tdcval[j], &tdc) == TDC64H::T_TDC) {
						if (tdc.ch == ch) {
							uint32_t hit = tdc.tdc4n + delay;

							#if 0
							std::cout << "#D Mark"
								<< " FEM: " << std::hex << fem
								<< " Ch: " << std::dec << ch
								<< " Hit: " << hit
								<< std::endl;
							#endif

							if (hit < fTimeRegionSize - leftwidth) {
								for (int k = -static_cast<int>(leftwidth) ; k < static_cast<int>(rightwidth) + 1 ; k++) {
									if ((hit + k) < fTimeRegionSize) {
										if constexpr (Track)
											fTouched[(hit+k)/64] |= uint64_t{1} << ((hit+k)%64);
										if(isMemberOfSubGroup){
											fSubTimeRegions[iSubTimeRegion][hit + k] &= ~markbit; // サブTimeRegionのビットを降ろす
										}
										else{
											fTimeRegion[hit + k] |= markbit;
										}
									} else if ((static_cast<int>(hit) + k) >= 0) {
										std::cout << "#E Over range hit!"
											<< " FEM: " << std::hex << fem
											<< " Ch: " << std::dec << ch
											<< " Hit: " << hit
											<< std::endl;
									}
								}
							}
						}
					}
				} else
				if (type == SubTimeFrame::TDC64L) {
					struct TDC64L::tdc64 tdc;
					if (TDC64L::Unpack(tdcval[j], &tdc) == TDC64L::T_TDC) {
						if (tdc.ch == ch) {
							uint32_t hit = tdc.tdc4n + delay;

							//std::cout << "#D Mark Ch: " << std::dec << ch
							//	<< " Hit: " << hit << std::endl;

							if (hit < fTimeRegionSize - leftwidth) {
								for (int k = -static_cast<int>(leftwidth) ; k < static_cast<int>(rightwidth) + 1 ; k++) {
									if ((hit + k) < fTimeRegionSize) {
										if constexpr (Track)
											fTouched[(hit+k)/64] |= uint64_t{1} << ((hit+k)%64);
										if(isMemberOfSubGroup){
											fSubTimeRegions[iSubTimeRegion][hit + k] &= ~markbit; // サブTimeRegionのビットを降ろす
										}
										else{
											fTimeRegion[hit + k] |= markbit;
										}
									} else if ((static_cast<int>(hit) + k) >= 0) {
										std::cout << "#E Over range hit!"
											<< " FEM: " << std::hex << fem
											<< " Ch: " << std::dec << ch
											<< " Hit: " << hit
											<< std::endl;
									}
								}
							}
						}
					}
				} else

				if (type == SubTimeFrame::TDC64H_V3) {
					struct TDC64H_V3::tdc64 tdc;
					if (TDC64H_V3::Unpack(tdcval[j], &tdc) == TDC64H_V3::T_TDC) {
						if (tdc.ch == ch) {
							uint32_t hit = tdc.tdc4n + delay;

							#if 0
							std::cout << "#D Mark"
								<< " FEM: " << std::hex << fem
								<< " Ch: " << std::dec << ch
								<< " Hit: " << hit
								<< std::endl;
							#endif

							if (hit < fTimeRegionSize - rightwidth) {
								for (int k = -static_cast<int>(leftwidth) ; k < static_cast<int>(rightwidth) + 1 ; k++) {
									if ((hit + k) < fTimeRegionSize) {
										if constexpr (Track)
											fTouched[(hit+k)/64] |= uint64_t{1} << ((hit+k)%64);
										if(isMemberOfSubGroup){
											fSubTimeRegions[iSubTimeRegion][hit + k] &= ~markbit; // サブTimeRegionのビットを降ろす
										}
										else{
											fTimeRegion[hit + k] |= markbit;
										}
									} else if ((static_cast<int>(hit) + k) >= 0) {
										std::cout << "#E Over range hit!"
											<< " FEM: " << std::hex << fem
											<< " Ch: " << std::dec << ch
											<< " Hit: " << hit
											<< " Mark: " << static_cast<int>(hit) + k
											<< std::endl;
									}
								}
							}
						}
					}
				} else
				if (type == SubTimeFrame::TDC64L_V3) {
					struct TDC64L_V3::tdc64 tdc;
					if (TDC64L_V3::Unpack(tdcval[j], &tdc) == TDC64L_V3::T_TDC) {
						if (tdc.ch == ch) {
							uint32_t hit = tdc.tdc4n + delay;

							//std::cout << "#D Mark Ch: " << std::dec << ch
							//	<< " Hit: " << hit << std::endl;

							if (hit < fTimeRegionSize - leftwidth) {
								for (int k = -static_cast<int>(leftwidth) ; k < static_cast<int>(rightwidth) + 1 ; k++) {
									if ((hit + k) < fTimeRegionSize) {
										if constexpr (Track)
											fTouched[(hit+k)/64] |= uint64_t{1} << ((hit+k)%64);
										if(isMemberOfSubGroup){
											fSubTimeRegions[iSubTimeRegion][hit + k] &= ~markbit; // サブTimeRegionのビットを降ろす
										}
										else{
											fTimeRegion[hit + k] |= markbit;
										}
									} else if ((static_cast<int>(hit) + k) >= 0) {
										std::cout << "#E Over range hit!"
											<< " FEM: " << std::hex << fem
											<< " Ch: " << std::dec << ch
											<< " Hit: " << hit
											<< std::endl;
									}
								}
							}
						}
					}
				}

			}

			//fMarkMask |= (0x1 << fMarkCount);
			//fMarkCount++;
			//std::cout << "#D Trig Mark entry : Module: " << fem << " Ch: " << ch << std::endl;
			//if (static_cast<unsigned int>(fMarkCount) > sizeof(uint32_t)) {
			//	std::cerr << "Entry Ch. exceed " << sizeof(uint32_t) << std::endl;
			//}
			//assert(fMarkCount <= static_cast<int>(sizeof(uint32_t)));
		}
	}


	return;
}

// Combine partitions before the single parent write. The common two-word
// case uses three LUTs. Other layouts include standalone wide ANDs.
template<bool ScanEdges, bool Skip, bool Sparse>
void Trigger::DirectPass()
{
	const bool blank=ScanEdges && fTMap.LookUp(0);
	const bool hasDirect=fHasDirect;
	bool previous=true; // tick zero is never emitted
	uint32_t next=0;
	auto edge=[&](uint32_t t, bool value) {
		if (!previous && value) fHits.push_back(t);
		previous=value;
	};
	auto walk=[&](auto lookup) {
		auto visit=[&](uint32_t t) {
			uint32_t mask=lookup(t);
			if constexpr (ScanEdges) {
				if (!mask && !hasDirect) return;
				if (mask) fTimeRegion[t] |= mask;
				// Even touched ticks often have no completed AND. Treat a
				// run of zeros as one transition, including negated formulas.
				if (!fTimeRegion[t]) return;
				if (next<t) edge(next,blank);
				next=t+1;
				edge(t,fTMap.LookUp(fTimeRegion[t]));
			} else if (!Skip || mask) {
				fTimeRegion[t] |= mask;
			}
		};
		if constexpr (Sparse) ForTouched(visit);
		else for (uint32_t t=0;t<fTimeRegionSize;++t) visit(t);
	};
	if (fPlans.size()==2 && fPlans[0].directTables.size()==131072 &&
	    fPlans[1].directTables.size()==65536) {
		const auto *a=fSubTimeRegions[0].get(), *b=fSubTimeRegions[1].get();
		const auto *lo=fPlans[0].directTables.data(), *tail=fPlans[1].directTables.data();
		walk([&](uint32_t t) {
			const auto x=a[t], y=b[t];
			if constexpr (Skip) if ((x & y)==UINT32_MAX) return 0u;
			return lo[x&65535] | lo[65536+(x>>16)] | tail[y&65535];
		});
	} else {
		walk([&](uint32_t t) {
			uint32_t mask=0;
			for (size_t i=0;i<fPlans.size();++i) {
				const auto& p=fPlans[i];
				const auto x=fSubTimeRegions[i][t];
				if constexpr (Skip) if (x==p.initial) continue;
				if (p.directTables.empty()) {
					if (!x) mask |= p.rules.front().parent;
				} else {
					mask |= p.directTables[x&65535];
					if (p.used>16) mask |= p.directTables[65536+(x>>16)];
				}
			}
			return mask;
		});
	}
	if constexpr (ScanEdges)
		if (next<fTimeRegionSize) edge(next,blank);
}

std::vector<uint32_t> *Trigger::Scan()
{
	if (fMode==subtr::Mode::Skip16 || fMode==subtr::Mode::Sparse16) {
		fHits.clear();
		if (fMode==subtr::Mode::Skip16) DirectPass<true,true,false>();
		else DirectPass<true,true,true>();
		return &fHits;
	}
	// --------------------------------
	// Process AND logic
	// --------------------------------
	Trigger::ScanSubTRandMarkMainTR();
	// --------------------------------
	// Finish processing AND logic, and marking MainTimeRegion
	// --------------------------------
	//std::cout << "#D Scan fMarkMask: " << std::hex << fMarkMask << std::endl;
	//std::cout << "#D Scan fEntryMask: " << std::hex << fEntryMask << std::endl;
	fHits.clear();
	fHits.resize(0);

	for (unsigned int i = 0 ; i < fTimeRegionSize - 1; i++) {
		#if 0
		if (((fEntryMask & fTimeRegion[i]) != fEntryMask)
		&& ((fEntryMask & fTimeRegion[i + 1]) == fEntryMask)) {
			fHits.emplace_back(i + 1);
		}
		#else
		if ((! fTMap.LookUp(fTimeRegion[i]))
		 && (fTMap.LookUp(fTimeRegion[i + 1]))) {
			fHits.emplace_back(i + 1);
		}
		#endif

		#if 0
		if (fTimeRegion[i] != 0) {
			std::cout << "#D Scan Time: " << std::dec << i
				<< " Bits: " << std::hex << fTimeRegion[i]
				//<< " Mask: " << fMarkMask << std::endl;
				<< " Mask: " << fEntryMask << std::endl;
		}
		#endif
	}

	return &fHits;
}

void Trigger::ScanSubTRandMarkMainTR()
{
	if (fMode==subtr::Mode::Fused16) return DirectPass<false,false,false>();
	if (fMode==subtr::Mode::Skip16) return DirectPass<false,true,false>();
	if (fMode==subtr::Mode::Sparse16) return DirectPass<false,true,true>();
	if (fMode != subtr::Mode::Legacy) {
		for (size_t i = 0; i < fPlans.size(); ++i)
			fPlans[i].scan(fPlans[i], fSubTimeRegions[i].get(), fTimeRegion, fSubTimeRegionSize);
		return;
	}
	for(const auto &p : fiSubTimeRegionMainTimeRegion){
		uint32_t iSubTimeRegion = p.first; // index of SubTimeRegion
		uint32_t iMainTimeRegion = p.second; // a bit in MainTimeRegion reserved by this SubTimeRegion

		for(uint32_t i = 0; i < fSubTimeRegionSize; ++i){
			if(fSubTimeRegions[iSubTimeRegion][i] == uint32_t(0u)){
				fTimeRegion[i] |= iMainTimeRegion;
			}
		}
	}
	return;
} // void Trigger::ScanSubTRandMarkMainTR()

std::vector<uint32_t> *Trigger::Exec(std::vector<struct HBFIndex> &hbf)
{
	for (auto &seg : hbf) {
		//fTrig->Mark(
		//	reinterpret_cast<unsigned char *>(inParts[mindex].GetData()),
		//	inParts[mindex].GetSize(),
		//	vfemid, dbl->Type);
		Trigger::Mark(seg.data, seg.size, seg.femId, seg.femType);
	}

	#if 0
	uint32_t *tr = fTrig->GetTimeRegion();
	std::cout << "####DDDD Hit TimeRegion: ";
	for (uint32_t ii = 0 ; ii < fTrig->GetTimeRegionSize() ; ii++) {
		if (tr[ii] != 0) {
		std::cout << " " << std::dec << i << ":"
			<< std::hex << std::setw(4) << std::setfill('0')
			<< tr[ii];
		}
	}
	std::cout << std::endl;
	#endif

	#if 0
	std::cout << "# HB: " << std::dec << i;
	for (size_t iifem = 0 ; iifem < block_map.size() ; iifem++) {
		struct DataBlock *dbl = &block_map[iifem][i];
		uint64_t vfemid = dbl->femId;
		uint64_t vhbframe = dbl->HBFrame;
		//std::cout << "# HB: " << std::dec << i
		//<< " FEM: " << std::hex << vfemid
		std::cout << " " << std::dec << (vfemid  & 0xff) << ":" << vhbframe;
	}
	std::cout << std::endl;
	#endif

	return Trigger::Scan();
}




#ifdef TEST_MAIN_TRIG
int main(int argc, char* argv[])
{
	Trigger trig;

	static char cbuf[16];
	uint64_t *pdata = reinterpret_cast<uint64_t *>(cbuf);

	uint64_t *buf = new uint64_t[1024*1024*8];


	int time_region = 1024 * 256; //18 bit
	trig.SetTimeRegion(time_region);

	trig.Entry(1, 26, 10);
	trig.Entry(1, 29, 0);


	//struct TDC64H::tdc64 tdc;
	int i = 0;
	while (true) {
		std::cin.read(cbuf, 8);
		//std::cin >> *pdata; 
		if (std::cin.eof()) break;
		buf[i++] = *pdata;

		std::cout << "\r "  << i << ": " << *pdata << "  " << std::flush;
	
	}
	//int len = i * sizeof(uint64_t);
	std::cout << std::endl;

	unsigned char *pcurr = reinterpret_cast<unsigned char *>(buf);
	unsigned char *pend = reinterpret_cast<unsigned char *>(buf + i);
	unsigned char *pnext = nullptr;
	while (true) {
		int len = TDC64H::GetHBFrame(pcurr, pend, &pnext);
		if (len <= 0) break;

		std::cout << "#D HB frame size: " << std::dec << len
			<< " curr: " << std::hex
			<< reinterpret_cast<uintptr_t>(pcurr)
			<< " next: "
			<< reinterpret_cast<uintptr_t>(pnext) << std::endl;

		pdata = reinterpret_cast<uint64_t *>(pcurr);
		#if 0
		for (unsigned int j = 0 ; j < len / sizeof(uint64_t) ; j++) {
			tdc64h_dump(pdata[j]);
		}
		#endif

		trig.InitParam();
		trig.Mark(reinterpret_cast<unsigned char *>(pdata), len, 1, 0);
		std::vector<uint32_t> *nhits = trig.Scan();
		std::cout << "# Hits: ";
		for (auto hit : *nhits) std::cout << " " << hit;
		std::cout << std::endl;
		std::cout << "Nhits: " << std::dec << nhits->size()
			<< " / " << time_region << std::endl;




		pcurr = pnext;
	}


	#if 0
	trig.Mark(reinterpret_cast<unsigned char *>(buf), len, 1);
	std::vector<uint32_t> *nhits = trig.Scan();
	std::cout << "# ";
	for (auto hit : *nhits) std::cout << " " << hit;
	std::cout << std::endl;
	std::cout << "Nhits: " << std::dec << nhits->size()
		<< " / " << time_region << std::endl;
	#endif

	return 0;
}
#endif
