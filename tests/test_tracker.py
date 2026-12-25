import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import clean_reports, load_episodes, DIN, START, END, STATUS, UPDATE, REASONS
from explore import rank_drugs, run as explore
from survival import scenarios, estimate, run as survival


def report(din="00101", status="Resolved", start="2024-01-01", end="2024-01-20",
           updated="2024-01-21", reason=None):
    return {DIN: din, STATUS: status, START: start, END: end, UPDATE: updated,
            "Reason": reason or next(iter(REASONS)), "Brand name": "Example", "Ingredients": "Sample",
            "Company Name": "Demo", "Anatomical Therapeutical Chemical (ATC) description": "Class A"}


def sample():
    return pd.DataFrame([report(), report(status="Actual shortage", end=None, updated="2024-03-30"),
                         report("00102", end=None, updated="2024-03-30"),
                         report("00103", "Actual shortage", end=None, updated="2023-12-01")])


def test_dashboard_and_survival_agree():
    data, audit = clean_reports(sample())
    assert len(data) == 1
    assert data["Drug number"].iat[0] == "00101"
    assert data["Observed days"].iat[0] == 89
    assert pd.isna(data["Days in shortage"].iat[0])
    assert audit["Duplicate episodes"] == 1
    assert audit["Missing or invalid observation end"] == 2
    assert len(scenarios(data)["Last update"]) == len(data)


def test_bad_open_row_cannot_hide_resolved():
    raw = pd.DataFrame([report(), report(status="Actual shortage", updated="2023-12-31")])
    data, _ = clean_reports(raw)
    assert data["Ended"].iat[0] and data["Observed days"].iat[0] == 19


def test_duplicate_order_is_stable():
    raw = pd.DataFrame([report(), report(end="2024-01-22", updated="2024-01-25"),
                        report("00102", "Actual shortage", updated="2024-02-01"),
                        report("00102", "Actual shortage", updated="2024-03-01")])
    a, _ = clean_reports(raw)
    b, _ = clean_reports(raw.iloc[::-1])
    pd.testing.assert_frame_equal(a, b)
    assert a["Observed days"].tolist() == [21, 60]


@pytest.mark.parametrize("prefix", ["", "Disclaimer\n"])
def test_header_and_din(tmp_path, prefix):
    file = tmp_path / "export.csv"
    file.write_text(prefix + sample().to_csv(index=False))
    cleaned, _ = load_episodes(file)
    assert cleaned["Drug number"].iat[0] == "00101"


def test_ranking_counts_episodes_not_packages():
    raw = pd.DataFrame([report(), report(), report(start="2024-02-01", end="2024-02-07", updated="2024-02-08"),
                        report("00200"), report("00300")])
    data, audit = clean_reports(raw)
    rank = rank_drugs(data)
    assert rank["Rank"].tolist() == [1, 2, 2]
    assert rank["Episodes"].tolist() == [2, 1, 1]
    assert sum(list(audit.values())[1:]) == len(raw)


def test_fixed_cutoff_and_sensitivity():
    raw = pd.DataFrame([report(), report("00102", "Actual shortage", updated="2024-01-10"),
                        report("00103", updated="2024-03-01")])
    clean, audit = clean_reports(raw, "2024-02-01")
    assert audit["Updated after cutoff"] == 1
    groups = scenarios(clean)
    assert groups["Last update"]["Observed days"].tolist() == [19, 9]
    assert groups["Reporting date"]["Observed days"].tolist() == [19, 31]
    assert groups["Resolved only"]["Observed days"].tolist() == [19]


def test_no_extrapolation_or_fictitious_median():
    data, _ = clean_reports(sample())
    _, summary = estimate(data, "test")
    assert summary["Median days"] is None
    assert summary["Still open at day 90"] is None
    assert summary["Still open at day 365"] is None


def test_missing_id_and_unknown_reason():
    raw = pd.DataFrame([report(None), report(reason="New category"), report("101", start="2016-01-01")])
    data, audit = clean_reports(raw)
    assert audit["Missing drug number"] == 1
    assert data["Reason"].tolist() == ["New category"]


def test_end_to_end_outputs(tmp_path):
    raw = pd.DataFrame([report(), report("00200", updated="2025-03-01", end="2025-02-01",
                                       reason=list(REASONS)[1]), report("00300", "Actual shortage",
                                       updated="2024-02-01")])
    data, _ = clean_reports(raw)
    explore(data, tmp_path)
    survival(data, tmp_path)
    table = pd.read_csv(tmp_path / "survival_summary.csv")
    assert table["Episodes"].iloc[0] == 3
    assert table["At risk at day 365"].iloc[0] == 1
    assert (tmp_path / "survival.png").is_file() and (tmp_path / "reasons.png").is_file()
    assert pd.read_csv(tmp_path / "drug_ranking.csv")["Episodes"].sum() == len(data)
