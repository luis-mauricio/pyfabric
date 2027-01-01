"""Window: data sets, plots, dialog to open files, and actions with a simulated mouse."""

import json
import os
import sqlite3
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from pyfabric import (
    FryDiagram, Line, Plane, StrainMohrDiagram, VollmerDiagram, WellmanDiagram,
    WoodcockDiagram, angle_between, circular_statistics, dip_isogons, fabric_indices,
    find_clusters, fold_shape, girdle_axis, intersection, line_from_pitch, matrix_strain,
    mean_orientation, outline_centres, pitch, plane_from_lines, project, projection_strain,
    read_ellipses, read_ellipsoids, read_faults, read_folds, read_lines, read_markers,
    read_outlines, read_planes, read_stations, read_thicknesses, read_veins, rf_phi, right_dihedra, rotate,
    significance, strain_along_line, stress_inversion, stress_on_plane, stress_ratio,
    symmetry_plane, talbot, theoretical_striations,
)
from pyfabric.gui.calculate import OPERATIONS, calculate, group_sets, rotated_set
from pyfabric.gui.data import DataSet, filter_report, read_data, read_located, read_section
from pyfabric.gui.fault_plots import (
    DIAGRAMS, ON_NET, FaultOptions, draw_faults, solve_stress,
)
from pyfabric.gui.fold_plots import (
    FoldOptions, axial_angle, choose_layer, draw_folds, find_layers, find_sections,
    fold_guides, layer_and_side, level_angle, quarter_fold,
)
from pyfabric.gui.map_plots import (
    NO_STATIONS, Background, MapDiagram, MapOptions, draw_map, picture_background,
)
from pyfabric.gui.plots import (
    FABRIC_DIAGRAMS, FabricOptions, RoseOptions, StereonetOptions, draw_fabric, draw_rose,
    draw_stereonet,
)
from pyfabric.gui.ellipsoid_plots import draw_veins
from pyfabric.gui.shear_box import ShearBox, Step, shape, strain_ellipse
from pyfabric.gui.strain_plots import Ellipse, StrainOptions, draw_strain, has_radii

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


sys.path.insert(0, DATA)
from generate_data import (  # noqa: E402
    FOLD, FOSSILS, LINEAMENTS, MAP, OBJECTS, STEREONET, generate, lineament_ends, map_points,
    strained_fossils, strained_objects, strained_picture,
)


def file(name):
    return os.path.join(DATA, name)


# Data sets, without the window


def test_change_and_undo():
    item = DataSet("a", "planes", [[120, 30], [118, 33]])
    item.set_value(0, 1, "35,5")
    assert item.data.dip[0] == 35.5 and item.changed
    item.add("N30E/30SE")
    assert (len(item), str(item.data[2])) == (3, "120/30")
    item.remove([0, 1])
    assert len(item) == 1
    for _ in range(3):
        item.undo()
    np.testing.assert_array_equal(item.values, [[120, 30], [118, 33]])
    assert not item.changed and not item.can_undo


@pytest.mark.parametrize("kind, text, message", [
    ("planes", "120/95", "dip must be between"), ("lines", "abc", "abc"),
    ("directions", "400", "azimuth must be between"), ("directions", "10 20", "write it as 45")])
def test_invalid_measurements_change_nothing(kind, text, message):
    item = DataSet("a", kind)
    with pytest.raises(ValueError, match=message):
        item.add(text)
    assert len(item) == 0 and not item.changed
    with pytest.raises(ValueError):
        DataSet("a", "planes", [[1, 2]]).set_value(0, 0, "x")


@pytest.mark.parametrize("kind, name, columns", [
    ("planes", "foliation.csv", {"dip_direction": "dip_direction", "dip": "dip"}),
    ("lines", "lineation.csv", {"trend": "trend", "plunge": "plunge"}),
    ("directions", "fractures.csv", {"azimuth": "strike"})])
@pytest.mark.parametrize("extension, decimal", [("csv", "."), ("csv", ","), ("xlsx", ".")])
def test_save_and_read_again(tmp_path, kind, name, columns, extension, decimal):
    item = read_data(file(name), kind, columns=columns)
    item.set_value(0, 0, "12.5")
    path = tmp_path / f"saved.{extension}"
    item.save(path, decimal)
    assert not item.changed and item.path == path
    keys = list(columns) if kind != "directions" else ["azimuth"]
    again = read_data(path, kind, columns={key: key for key in keys})
    np.testing.assert_allclose(again.values, item.values)
    item.undo()
    assert item.changed  # different from the saved file


def test_lengths_of_directions():
    item = DataSet("a", "directions", [[10, 2], [100, 1]])
    item.add("50 3")
    assert list(item.lengths) == [2, 1, 3] and item.columns == ("azimuth", "length")
    _, text = draw_rose(Figure(), [item], RoseOptions())
    assert str(circular_statistics([10, 100, 50], [2, 1, 3])) in text


# Plots, without the window


def test_results_are_those_of_pyfabric():
    item = read_data(file("foliation.csv"), "planes")
    net, text = draw_stereonet(Figure(), [item], item, StereonetOptions(
        contours=True, statistics=True, great_circles=True, confidence=95))
    assert str(mean_orientation(read_planes(file("foliation.csv")), 95)) in text
    assert "Maximum: 35.0 × at 120/27" in text
    strikes, text = draw_rose(Figure(), [item], RoseOptions(polar=True))
    assert str(circular_statistics(item.data.strike)) in text  # strikes are never polar


@pytest.mark.parametrize("options", [
    dict(projection="equal_angle", contours=True), dict(hemisphere="upper", statistics=True),
    dict(method="scalar_product", contours=True, style="floating"),
    dict(contours=True, levels=[2, 4], cell=2, style="steps"),
    dict(contours=True, levels=[4, 2]), dict(grid=10, degrees="clockwise", legend=False)])
@pytest.mark.parametrize("n", [0, 1, 2, 30])
def test_no_option_stops_the_plot(options, n):
    rng = np.random.default_rng(0)
    values = np.column_stack([rng.uniform(0, 360, n), rng.uniform(0, 90, n)])
    for kind in ("planes", "lines"):
        item = DataSet("a", kind, values)
        figure = Figure()
        net, _ = draw_stereonet(figure, [item], item, StereonetOptions(**options))
        assert figure.axes and net is not None
        draw_rose(figure, [item], RoseOptions(style="floating", interval=15))


def random_set(kind, n, seed=0, name="a"):
    rng = np.random.default_rng(seed)
    return DataSet(name, kind, np.column_stack([rng.uniform(0, 360, n), rng.uniform(1, 89, n)]))


@pytest.mark.parametrize("key, function", [
    ("planes_angle", angle_between), ("lines_angle", angle_between),
    ("plane_line_angle", angle_between), ("intersection", intersection),
    ("plane_from_lines", plane_from_lines), ("symmetry_plane", symmetry_plane),
    ("pitch", pitch)])
def test_pairs_are_those_of_pyfabric(key, function):
    operation = OPERATIONS[key]
    first, second = random_set(operation.first, 12), random_set(operation.second, 12, 1)
    result = calculate(key, first, second)
    expected = function(first.data, second.data)
    assert len(result.rows) == len(result.values) == 12
    if operation.result == "angle":
        np.testing.assert_allclose(result.values, expected)
        with pytest.raises(ValueError, match="cannot be added"):
            result.data_set("b")
    else:
        item = result.data_set("b")
        assert item.kind == operation.result and item.changed
        np.testing.assert_allclose(angle_between(item.data, expected), 0, atol=1e-5)
    one = calculate(key, first, second.data[3])  # a single value with every row
    np.testing.assert_allclose(
        [v if operation.result == "angle" else v.vector for v in one.values],
        function(first.data, second.data[3]) if operation.result == "angle"
        else function(first.data, second.data[3]).vector, atol=1e-9)


def test_pitch_and_its_note():
    plane, line = Plane(120, 30), line_from_pitch(Plane(120, 30), 40)
    result = calculate("pitch", plane, line)
    assert result.rows[0][2] == "40.0°" and not result.note
    assert "up to 30.0° away" in calculate("pitch", plane, Line(120, 60)).note
    assert str(calculate("line_from_pitch", plane, 40.0).values[0]) == str(line)
    assert "must be between 0 and 180" in calculate("line_from_pitch", plane, 190.0).rows[0][2]


def test_pairs_without_a_result():
    first = DataSet("a", "planes", [[120, 30], [120, 30]])
    result = calculate("intersection", first, DataSet("b", "planes", [[120, 30], [30, 60]]))
    assert "parallel" in result.rows[0][2] and "1 of 2 pairs" in result.note
    assert len(result.data_set("c")) == 1 and str(result).count("\t") == 6
    for second, message in ((random_set("planes", 3), "2 and 3 measurements"),
                            (random_set("lines", 2), "must have planes"),
                            (DataSet("b", "planes"), "no measurements")):
        with pytest.raises(ValueError, match=message):
            calculate("intersection", first, second)
    with pytest.raises(ValueError, match="no results"):
        calculate("intersection", first, Plane(120, 30)).data_set("c")


@pytest.mark.parametrize("kind", ["planes", "lines"])
def test_rotated_set(kind):
    item, axis = random_set(kind, 9), Line(40, 20)
    result = rotated_set(item, axis, -35)
    np.testing.assert_allclose(
        angle_between(result.data, rotate(item.data, axis, -35)), 0, atol=1e-5)
    assert result.name == "a, -35° around 040/20" and result.changed and len(item) == 9
    with pytest.raises(ValueError, match="only planes and lines"):
        rotated_set(DataSet("a", "directions", [[10]]), axis, 5)


def test_clusters_and_their_sets():
    item = read_data(file("joints.csv"), "planes")
    analysis = find_clusters(item.data, 3, 95)
    net, text = draw_stereonet(Figure(), [item], item, StereonetOptions(
        clusters=True, cluster_density=3, confidence=95))
    assert str(analysis) in text
    labels = net.ax.get_legend_handles_labels()[1]
    assert not any("poles" in label for label in labels)  # drawn once, by group
    parts = group_sets(item, analysis)
    assert sum(len(part) for part in parts) == len(item) and parts[-1].name.endswith("no group")
    for part, group in zip(parts, analysis.groups):
        np.testing.assert_array_equal(part.values, item.values[group.members])
    few = random_set("lines", 4)
    net, text = draw_stereonet(Figure(), [few], few, StereonetOptions(clusters=True))
    assert "Clusters: at least 5" in text and net.ax.get_legend_handles_labels()[1]


def test_fabric_diagrams():
    sets = [read_data(file("foliation.csv"), "planes"), read_data(file("lineation.csv"), "lines")]
    sets[1].color = "#D55E00"
    data = [item.data for item in sets]
    for key, expected in (("woodcock", WoodcockDiagram(data)), ("vollmer", VollmerDiagram(data))):
        plot, text = draw_fabric(Figure(), sets, FabricOptions(key))
        np.testing.assert_allclose(plot.points, expected.points)
        assert all(str(fabric_indices(d)) in text for d in data)
        assert [line.get_color() for line in plot.ax.lines[-2:]] == [s.color for s in sets]
    plot, text = draw_fabric(Figure(), sets, FabricOptions("significance"))
    assert str(significance(data[0])) in text
    labels = [t.get_text() for t in plot.ax.get_legend().get_texts()]
    assert labels[-2:] == ["foliation", "lineation"] and "95% limit" in labels
    _, text = draw_fabric(Figure(), sets, FabricOptions("orientation_cylindricity"))
    mean = mean_orientation(data[0])
    assert f"Preferred orientation R: {mean.preferred_orientation:.0f}%" in text


@pytest.mark.parametrize("key", FABRIC_DIAGRAMS)
@pytest.mark.parametrize("n", [0, 1, 2, 5])
def test_fabric_diagrams_with_few_data(key, n):
    sets = [random_set("planes", n), DataSet("b", "directions", [[10]])]
    plot, text = draw_fabric(Figure(), sets, FabricOptions(key))
    assert "directions are shown in the rose" in text
    assert (plot is not None) == (n >= (5 if key == "significance" else 2))
    sets[0].visible = sets[1].visible = False
    assert draw_fabric(Figure(), sets, FabricOptions(key))[0] is None


# The window

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore, QtGui, QtWidgets  # noqa: E402

from pyfabric.gui import project as project_file, settings  # noqa: E402
from pyfabric.gui.open_dialog import OpenDialog, guess  # noqa: E402
from pyfabric.gui.panels import FaultPanel, StrainPanel  # noqa: E402
from pyfabric.gui.window import Window  # noqa: E402
from pyfabric.gui.zoom import limits_of, set_limits  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture(autouse=True)
def preferences(tmp_path_factory, monkeypatch):
    """The tests do not change the preferences of the user, such as the recent files."""
    path = str(tmp_path_factory.mktemp("settings") / "test.ini")
    monkeypatch.setattr(settings, "store", lambda: QtCore.QSettings(
        path, QtCore.QSettings.Format.IniFormat))


@pytest.fixture
def window(app, monkeypatch):
    window = Window()
    window.errors, window.answer, window.questions = [], True, []

    def confirm(question):
        window.questions.append(question)
        return window.answer

    monkeypatch.setattr(window, "show_error", window.errors.append)
    monkeypatch.setattr(window, "_confirm", confirm)
    window.show()
    app.processEvents()
    yield window
    window.answer = True
    window.close()
    window.deleteLater()


def mouse(window, name, x, y, button=None):
    canvas = window.stereonet.canvas
    canvas.draw()
    px, py = window.net.ax.transData.transform((x, y))
    canvas.callbacks.process(name, MouseEvent(name, canvas, px, py, button=button))


@pytest.mark.parametrize("names, expected", [
    (["dip_direction", "dip"], ("planes", 0)), (["Strike", "Dip"], ("planes", 1)),
    (["strike", "dip", "side"], ("planes", 1)), (["Atitude"], ("planes", 2)),
    (["trend", "plunge"], ("lines", 0)), (["strike"], ("directions", 0)),
    (["azimuth", "length"], ("directions", 1)), (["a", "b"], ("planes", 0)),
    (["dip", "dip", "dip_direction"], ("planes", 0)),
    (["dip_direction", "dip", "trend", "plunge"], ("faults", 0)),
    (["strike", "dip", "trend", "plunge", "sense"], ("faults", 1)), ([], ("planes", 0))])
def test_guess(names, expected):
    assert guess(names) == expected


@pytest.mark.parametrize("name, kind, n", [
    ("foliation.csv", "planes", 50), ("lineation.csv", "lines", 50),
    ("fractures.csv", "directions", 80)])
def test_open_a_known_file(app, name, kind, n):
    dialog = OpenDialog(file(name))
    dialog.accept()
    assert dialog.result() == dialog.DialogCode.Accepted
    assert (dialog.result_sets[0].kind, len(dialog.result_sets[0])) == (kind, n)


def test_open_a_file_with_other_names(app, tmp_path):
    path = tmp_path / "field.csv"
    path.write_text("Outcrop 12\nstation;az;incl;B\n1;120,5;30;x\n2;118;95;y\n3;125;28;z\n")
    dialog = OpenDialog(path)
    dialog.header.setValue(2)
    dialog.accept()
    assert not dialog.result_sets and "choose the column" in dialog.message.text()
    for key, title in (("dip_direction", "B: az"), ("dip", "C: incl")):
        dialog.columns[key].setCurrentText(title)
    dialog.accept()
    assert "row 4: dip must be between 0 and 90" in dialog.message.text()
    dialog.skip.setChecked(True)
    dialog.accept()
    np.testing.assert_allclose(dialog.result_sets[0].values, [[120.5, 30], [125, 28]])
    assert len(dialog.notes) == 1


def test_open_strike_with_the_right_hand_rule(app, tmp_path):
    path = tmp_path / "field.xlsx"
    import pandas as pd
    pd.DataFrame({"Strike": [30, 40], "Dip": [30, 50]}).to_excel(path, index=False)
    dialog = OpenDialog(path)
    dialog.accept()
    assert not dialog.result_sets and "two planes" in dialog.message.text()
    dialog.right_hand.setChecked(True)
    dialog.accept()
    np.testing.assert_allclose(dialog.result_sets[0].values, [[120, 30], [130, 50]])


def test_excel_without_names_and_gon(app, tmp_path):
    import pandas as pd
    path = tmp_path / "field.xlsx"
    pd.DataFrame([[100, 50], [200, 20]]).to_excel(path, index=False, header=False)
    dialog = OpenDialog(path)
    dialog.header.setValue(0)
    dialog.kind.setCurrentIndex(dialog.kind.findData("lines"))
    dialog.columns["trend"].setCurrentIndex(1)
    dialog.columns["plunge"].setCurrentIndex(2)
    dialog.unit.setCurrentIndex(1)
    np.testing.assert_allclose(dialog.load()[0].values, [[90, 45], [180, 18]])


def test_damaged_file_gives_a_message(window, tmp_path):
    path = tmp_path / "bad.xlsx"
    path.write_text("not a spreadsheet")
    window.open(path)
    assert len(window.errors) == 1 and "bad.xlsx" in window.errors[0]


@pytest.mark.parametrize("projection", [
    "equal_area", "equal_angle", "orthographic", "kavraiskii"])
@pytest.mark.parametrize("hemisphere", ["lower", "upper"])
def test_click_gives_the_orientation(window, projection, hemisphere):
    controls = window.stereonet_panel.controls
    controls["projection"].setCurrentIndex(controls["projection"].findData(projection))
    controls["hemisphere"].setCurrentIndex(controls["hemisphere"].findData(hemisphere))
    line = Line(210, 25)
    x, y = project(line, projection, hemisphere)
    mouse(window, "motion_notify_event", x, y)
    assert "Line 210/25" in window.position.text() and "030/65" in window.position.text()
    mouse(window, "button_press_event", x, y, 1)
    assert angle_between(window.clicked, line) < 0.01
    great_circle = window._clicked_artists[1]
    middle = project(Line(30, 65), projection, hemisphere)
    points = great_circle.get_xydata()
    assert np.nanmin(np.hypot(*(points - np.array(middle)).T)) < 0.02
    count = len(window.net.ax.get_children())
    mouse(window, "button_press_event", 0, 0, 1)
    assert len(window.net.ax.get_children()) == count  # the first click was erased
    window.clear_click()
    assert window.clicked is None and not window._clicked_artists


def test_clicks_that_do_not_count(window):
    mouse(window, "button_press_event", 0.9, 0.9, 1)  # outside the net
    mouse(window, "button_press_event", 0, 0, 3)  # other button
    window.stereonet.toolbar.zoom()
    mouse(window, "button_press_event", 0, 0, 1)
    assert window.clicked is None
    window.stereonet.toolbar.zoom()
    mouse(window, "motion_notify_event", 0.9, 0.9)
    assert window.position.text() == ""


def test_edit_in_the_table(window):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    model, item = window.table, window.selected
    before = window.results.toPlainText()
    assert model.setData(model.index(0, 1), "80")
    assert item.values[0, 1] == 80 and window.results.toPlainText() != before
    assert "*" in window.list.item(0).text()
    assert not model.setData(model.index(0, 1), "95")
    assert "between 0 and 90" in window.message.text()
    window.undo_action.trigger()
    assert window.results.toPlainText() == before and "*" not in window.list.item(0).text()
    window.view.selectRow(3)
    window.remove_action.trigger()
    assert len(item) == 49 and model.rowCount() == 49


def test_type_measurements(window):
    window.new_set("lines")
    for text in ("210/25", "S30W/25", "wrong", "200/30,5"):
        window.entry.setText(text)
        window.entry.returnPressed.emit()
        assert window.entry.text() == ("wrong" if text == "wrong" else "")
    np.testing.assert_allclose(window.selected.values, [[210, 25], [210, 25], [200, 30.5]])


def test_several_data_sets(window):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    window.add_set(read_data(file("lineation.csv"), "lines"))
    colors = {item.color for item in window.sets}
    labels = window.net.ax.get_legend_handles_labels()[1]
    assert len(colors) == 2 and len(labels) == 2
    window.list.item(0).setCheckState(QtCore.Qt.CheckState.Unchecked)
    assert len(window.net.ax.get_legend_handles_labels()[1]) == 1
    window.list.setCurrentRow(0)
    assert window.results.toPlainText().startswith("foliation")
    window.add_set(read_data(file("fractures.csv"), "directions"))
    assert window.tabs.currentWidget() is window.rose
    assert "directions, n = 80" in window.results.toPlainText()
    for _ in range(3):
        window.close_action.trigger()
    assert not window.sets and window.table.rowCount() == 0


def test_check_marks_control_both_plots(window):
    """An unchecked data set disappears, even if it is the selected one."""
    for name, kind in (("fold", "planes"), ("lineation", "lines"), ("fractures", "directions")):
        window.add_set(read_data(file(f"{name}.csv"), kind))

    def check(row, value):
        state = QtCore.Qt.CheckState
        window.list.item(row).setCheckState(state.Checked if value else state.Unchecked)

    text = window.results.toPlainText
    assert len(window.rose.figure.axes) == 3
    assert all(name in text() for name in ("fold", "lineation", "fractures"))
    check(2, False)  # fractures is still selected
    assert len(window.rose.figure.axes) == 2 and "fractures" not in text()
    check(0, False)
    check(1, False)
    assert not window.rose.figure.axes and "Check the data" in text()
    window.tabs.setCurrentWidget(window.stereonet)
    window.list.setCurrentRow(0)
    window.stereonet_panel.controls["contours"].setChecked(True)
    window.stereonet_panel.controls["statistics"].setChecked(True)
    assert not window.net.ax.get_legend_handles_labels()[0] and "Check the data" in text()
    check(0, True)
    assert "Maximum" in text() and window.net.ax.get_legend_handles_labels()[0]
    window.list.setCurrentRow(2)
    assert "rose diagram" in text()


def test_options_of_the_panel(window):
    window.add_set(read_data(file("fold.csv"), "planes"))
    panel = window.stereonet_panel
    assert not panel.controls["method"].isEnabled()
    panel.controls["contours"].setChecked(True)
    assert "Maximum" in window.results.toPlainText() and panel.controls["method"].isEnabled()
    panel.levels.setText("2; 4,5")
    panel.levels.editingFinished.emit()
    assert "Levels (%): 2.0, 4.5" in window.results.toPlainText()
    panel.levels.setText("a")
    panel.levels.editingFinished.emit()
    assert panel.options.levels == [2, 4.5]
    panel.controls["projection"].setCurrentIndex(1)
    assert not panel.controls["contours"].isEnabled()
    assert "Maximum" not in window.results.toPlainText()


def test_original_file_is_not_replaced_without_asking(window, tmp_path):
    path = tmp_path / "field.csv"
    text = "station,trend,plunge\nA1,210,25\nA2,200,30\n"
    path.write_text(text)
    window.add_set(read_data(path, "lines"))
    window.selected.set_value(0, 1, "26")
    window.answer = False
    window.save_data(path)
    assert path.read_text() == text and "names of its columns" in window.questions[0]
    window.answer = True
    window.save_data(path)
    assert path.read_text(encoding="utf-8-sig") == (
        "trend,plunge,station\n210.0,26.0,A1\n200.0,30.0,A2\n")
    window.save_data(tmp_path / "other.csv")
    assert len(window.questions) == 2 and not window.errors
    assert read_lines(tmp_path / "other.csv").plunge[0] == 26
    window.save_data(tmp_path / "missing" / "other.csv")
    assert len(window.errors) == 1


def test_changes_are_not_lost_when_closing(window):
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    window.selected.add("110/20")
    window.answer = False
    window.close_action.trigger()
    assert len(window.sets) == 1
    assert not window.close() and len(window.questions) == 2


def choose(box, data):
    index = next(i for i in range(box.count()) if box.itemData(i) is data or (
        isinstance(data, str) and box.itemData(i) == data))
    box.setCurrentIndex(index)


def test_calculator_with_typed_values(window):
    tool = window.calculator
    choose(tool.operation, "intersection")
    assert not tool.add.isEnabled() and tool.table.rowCount() == 0
    tool.first.text.setText("120/30")
    tool.second.text.setText("abc")
    assert "abc" in tool.message.text() and tool.result is None
    tool.second.text.setText("N30W/60SW")
    line = intersection(Plane(120, 30), Plane(240, 60))
    assert tool.table.item(0, 2).text() == str(line) and not tool.message.text()
    tool.copy.click()
    assert QtWidgets.QApplication.clipboard().text().endswith(str(line))
    window.tabs.setCurrentWidget(window.rose)
    tool.add.click()
    assert window.selected.kind == "lines" and window.tabs.currentWidget() is window.stereonet
    assert tool.table.item(0, 2).text() == str(line)  # the typed values are kept
    choose(tool.operation, "planes_angle")
    assert not tool.add.isEnabled() and tool.table.item(0, 2).text().endswith("°")


def test_calculator_with_data_sets_and_the_clicked_point(window):
    planes = random_set("planes", 6)
    window.add_set(planes)
    window.add_set(random_set("lines", 6, name="b"))
    tool = window.calculator
    choose(tool.operation, "plane_line_angle")
    assert [tool.first.box.count(), tool.second.box.count()] == [2, 2]
    choose(tool.first.box, planes)
    tool.second.click.click()
    assert "Click on the stereonet" in window.message.text()
    mouse(window, "button_press_event", *project(Line(210, 25)), 1)
    tool.second.click.click()
    assert tool.second.text.text() == "210.0/25.0" and tool.table.rowCount() == 6
    planes.remove([0])
    window._data_changed()
    assert tool.table.rowCount() == 5  # follows the corrections
    window.list.setCurrentRow(0)
    window.close_action.trigger()
    assert tool.first.box.currentData() is None and tool.table.rowCount() == 0


def test_rotation_window(window):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    window.add_set(read_data(file("fractures.csv"), "directions"))
    tool, original = window.rotation, window.sets[0]
    tool.open_beside()
    assert tool.data.count() == 1
    tool.button.click()
    assert tool.message.text() and len(window.sets) == 2
    tool.axis.setText("40/10")
    tool.angle.setText("-20,5")
    tool.button.click()
    assert len(window.sets) == 3 and not tool.message.text()
    expected = rotate(original.data, Line(40, 10), -20.5)
    np.testing.assert_allclose(angle_between(window.selected.data, expected), 0, atol=1e-5)
    assert tool.data.currentData() is original


OUTCROPS = """outcrop;lithology;dip direction;dip;notes
10;schist;120,5;30;fold, tight
2;gneiss;118;95;wrong
2;gneiss;118;40;
;schist;125;28;"near; road"
7;;300;10;
"""


@pytest.fixture
def outcrops(tmp_path):
    path = tmp_path / "field.csv"
    path.write_text(OUTCROPS)
    return read_data(path, "planes", on_error="skip")


def test_other_columns_are_read_and_saved(outcrops, tmp_path):
    item = outcrops
    assert item.extra_names == ("outcrop", "lithology", "notes")
    assert item.extra[:, 2].tolist() == ["fold, tight", "", "near; road", ""]  # row 3 is out
    assert item.values[:, 1].tolist() == [30, 40, 28, 10]
    for name, decimal in (("a.csv", "."), ("b.csv", ","), ("c.xlsx", ".")):
        item.save(tmp_path / name, decimal)
        again = read_data(tmp_path / name, "planes")
        assert again.extra_names == item.extra_names and (again.extra == item.extra).all()
        np.testing.assert_allclose(again.values, item.values)


@pytest.mark.parametrize("kind, header, row", [
    ("lines", "trend,plunge", "210,25"), ("directions", "azimuth", "45"),
    ("directions", "azimuth,length", "45,12"), ("ellipses", "ratio,phi", "2,30"),
    ("faults", "dip_direction,dip,trend,plunge,sense", "120,60,110,59,normal"),
    ("veins", "trend,plunge,strain", "210,25,extension")])
def test_other_columns_of_each_kind(tmp_path, kind, header, row):
    path = tmp_path / "a.csv"
    path.write_text(f"bed,{header},date\n007,{row},2024-05-01\n")
    columns = {"columns": {"azimuth": "azimuth", "length": "length"}} if "length" in header else {}
    item = read_data(path, kind, **columns)
    assert item.extra_names == ("bed", "date") and item.extra.tolist() == [["007", "2024-05-01"]]
    for name in ("b.csv", "b.xlsx"):
        item.save(tmp_path / name)
        again = read_data(tmp_path / name, kind, **columns)
        assert again.extra.tolist() == item.extra.tolist()


def test_kinds_without_other_columns(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("x,y,bed\n1,2,a\n3,4,b\n")
    assert read_data(path, "boundary").extra_names == ()
    with pytest.raises(ValueError, match="other columns"):
        DataSet("a", "boundary", [[1, 2]], extra=(["bed"], [["a"]]))


def test_other_columns_of_stations(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("lat;long;tipo;atitude;bed\n22,5;43,5;P;N30E/30SE;a\n"
                    "22,6;43,6;L;210/25;b\n22,7;43,7;P;120/20;c\n")
    planes, lines = read_located(path, "stations")
    assert planes.extra.tolist() == [["a"], ["c"]] and lines.extra.tolist() == [["b"]]


def test_names_that_would_be_read_as_measurements(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("orientation,Dip,trend,path\n120/30,x,200,p\n")
    item = read_data(path, "planes")
    item.set_declination(-21.5)
    assert item.extra_titles == ("Dip", "trend_not_corrected", "path")
    item.save(path)
    again = read_data(path, "planes")
    assert again.extra_names == ("Dip_original", "trend_not_corrected", "path_original")
    np.testing.assert_allclose(again.values, [[98.5, 30]])


def test_dates_and_numbers_in_excel(tmp_path):
    path = tmp_path / "a.xlsx"
    pd.DataFrame({"trend": [210, 200], "plunge": [25, 30], "outcrop": [12, 3],
                  "date": pd.to_datetime(["2024-05-01", "2024-06-02"])}).to_excel(path, index=False)
    item = read_data(path, "lines")
    assert item.extra.tolist() == [["12", "2024-05-01"], ["3", "2024-06-02"]]
    item.save(path)
    assert pd.read_excel(path)["outcrop"].tolist() == [12, 3]


def test_filter(outcrops, tmp_path):
    item = outcrops
    assert list(item.choices("outcrop").items()) == [("2", 1), ("7", 1), ("10", 1), ("", 1)]
    item.set_filter("lithology", ["schist"])
    assert len(item) == 2 and item.total == 4 and item.numbers.tolist() == [1, 3]
    assert str(item.data[1]) == "125/28" and filter_report([item]) == (
        "Filter: field, lithology = schist: 2 of 4 rows")
    # The corrections go to the right rows.
    item.set_value(1, 1, "29")
    assert item.whole.values[:, 1].tolist() == [30, 40, 29, 10]
    item.set_extra(1, 0, "11")
    assert item.whole.extra[:, 0].tolist() == ["10", "2", "11", "7"]
    item.set_extra(1, 1, "mica schist")  # it does not disappear
    assert len(item) == 2
    item.undo()
    item.set_filter("lithology", ["schist"])
    item.add("100/50")
    assert item.extra[-1].tolist() == ["", "schist", ""] and len(item) == 3
    item.remove([0])
    assert item.whole.values[:, 1].tolist() == [40, 29, 10, 50]
    item.undo()
    item.undo()
    item.set_declination(10)
    assert item.whole.values[:, 0].tolist() == [130.5, 128, 135, 310]
    item.save(tmp_path / "all.csv")  # a filter does not lose data
    assert not item.changed and len(read_data(tmp_path / "all.csv", "planes")) == 4
    item.set_filter("lithology", ["schist", "gneiss"])
    with pytest.raises(ValueError, match="only one value"):
        item.add("100/50")
    item.set_filter("lithology", [])
    assert len(item) == 0 and "= none: 0 of 4" in filter_report([item])
    item.set_filter(None)
    assert len(item) == 4 and not filter_report([item])
    with pytest.raises(ValueError, match="no column"):
        item.set_filter("x")


def test_filtered_faults_are_checked_in_the_right_row():
    data = read_data(file("faults.csv"), "faults")
    item = DataSet("a", "faults", data.values, extra=(["side"], [["ab"[i % 2]] for i in range(40)]))
    item.set_filter("side", ["b"])
    item.set_used(2, False)
    assert np.flatnonzero(~item.whole.used).tolist() == [5]
    assert len(item.part(False)) == 1 and len(item.part(True)) == 39
    axes = solve_stress(item, FaultOptions())
    expected = solve_stress(DataSet("b", "faults", np.delete(data.values[1::2], 2, 0)),
                            FaultOptions())
    assert axes.ratio == expected.ratio and len(axes.deviations) == 20


def test_separate_and_other_calculations_keep_the_columns(outcrops):
    parts = outcrops.separate("lithology")
    assert [(p.name, len(p)) for p in parts] == [
        ("field, gneiss", 1), ("field, schist", 2), ("field, (blank)", 1)]
    assert parts[1].extra[:, 0].tolist() == ["10", ""]
    outcrops.set_filter("lithology", ["schist"])
    assert [p.name for p in outcrops.separate("outcrop")] == ["field, 10", "field, (blank)"]
    assert rotated_set(outcrops, Line(0, 90), 10).extra.tolist() == outcrops.extra.tolist()


def test_filter_in_the_window(window, outcrops):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    assert not window.filter.isVisible()
    window.add_set(outcrops)
    box, state = window.filter, QtCore.Qt.CheckState
    assert box.isVisible() and not box.values.isVisible()
    assert window.table.columnCount() == 5 and "schist" == window.table.data(window.table.index(0, 3))
    box.column.setCurrentText("lithology")
    assert box.values.isVisible() and box.values.count() == 3
    assert "Filter" not in window.results.toPlainText()
    box.values.item(0).setCheckState(state.Unchecked)
    box.values.item(2).setCheckState(state.Unchecked)
    assert "Filter: field, lithology = schist: 2 of 4 rows" in window.results.toPlainText()
    assert "field (planes, n = 2)" in window.results.toPlainText()
    assert "2/4" in window.list.item(1).text() and window.table.rowCount() == 2
    vertical = QtCore.Qt.Orientation.Vertical
    assert [window.table.headerData(i, vertical) for i in (0, 1)] == [1, 3]
    index = window.table.index(1, 2)
    assert window.table.setData(index, "12") and outcrops.whole.extra[2, 0] == "12"
    for tab in range(window.tabs.count()):  # nothing left in any plot
        window.tabs.setCurrentIndex(tab)
        box.none.click()
        assert not box.separate.isEnabled() and window.table.rowCount() == 0
        box.all.click()
        assert window.table.rowCount() == 4
    window.tabs.setCurrentWidget(window.stereonet)
    box.separate.click()
    assert [item.name for item in window.sets[2:]] == [
        "field, gneiss", "field, schist", "field, (blank)"]
    assert not outcrops.visible and len({item.color for item in window.sets[1:]}) == 4
    window.list.setCurrentRow(1)
    box.column.setCurrentIndex(0)
    assert outcrops.filter is None and not box.values.isVisible()
    window.list.setCurrentRow(0)
    assert not box.isVisible()


def test_filter_with_other_kinds_in_the_window(window):
    for name, kind in (("faults.csv", "faults"), ("veins.csv", "veins"),
                       ("ellipses.csv", "ellipses"), ("fractures.csv", "directions")):
        data = read_data(file(name), kind)
        names = [["ab"[i % 2]] for i in range(len(data))]
        window.add_set(DataSet(kind, kind, data.values, extra=(["part"], names)))
        window.filter.column.setCurrentText("part")
        half = len(data) // 2
        window.filter.values.item(1).setCheckState(QtCore.Qt.CheckState.Unchecked)
        assert f"part = a: {half} of {len(data)} rows" in window.results.toPlainText()
        window.filter.none.click()
        assert window.table.rowCount() == 0
        window.filter.all.click()
    window.list.setCurrentRow(0)
    assert window.table.headerData(5, QtCore.Qt.Orientation.Horizontal) == "Deviation"
    assert window.table.data(window.table.index(1, 6)) == "b"
    assert "°" in window.table.data(window.table.index(1, 5))


def test_notes_stay_after_the_cone_is_placed(window):
    item = strain_set("veins")
    item.set_declination(5)
    window.add_set(item)
    cone_click(window, cone_end(window, 0, 50))
    assert "Magnetic declination applied: veins 5° E" in window.results.toPlainText()


def fill_window(window):
    """Work in all the tabs, with options that are not the usual ones."""
    for item in read_data(file("outcrops.csv"), "planes").separate("lithology"):
        window.add_set(item)
    window.set_filter("outcrop", ["1", "3"])
    window._change(lambda item: item.set_declination(-21.5))
    window._change(lambda item: item.set_extra(0, 0, "11"))
    window.selected.color, window.selected.marker = "#123456", "D"
    for name, kind in (("fractures.csv", "directions"), ("faults.csv", "faults"),
                       ("quarter_folds.csv", "folds"), ("fold_upper.csv", "boundary"),
                       ("fold_lower.csv", "boundary"), ("centres.csv", "centres"),
                       ("ellipses.csv", "ellipses"), ("veins.csv", "veins")):
        window.add_set(read_data(file(name), kind))
        if kind == "faults":
            window._change(lambda item: item.set_used(3, False))
    for item in read_located(file("stations.csv"), "stations"):
        window.add_set(item)
    net, rose = window.stereonet_panel, window.rose_panel
    net.controls["contours"].setChecked(True)
    net.controls["statistics"].setChecked(True)
    choose(net.controls["style"], "steps")
    choose(net.controls["grid"], 10)
    net.levels.setText("2 4,5")
    net._read_levels()
    choose(rose.controls["interval"], 10)
    choose(window.fabric_panel.controls["diagram"], "vollmer")
    window.faults_panel.set_axis("sigma1", Line(30, 5))
    choose(window.faults_panel.controls["method"], "typed")
    window.faults_panel.controls["ratio"].setValue(0.35)
    window._select_set(next(i for i in window.sets if i.name == "fold_upper"))
    choose(window.folds_panel.controls["diagram"], "isogons")
    window.folds_panel.controls["step"].setValue(20)
    window.folds_panel.controls["tilt"].setValue(3)
    window.tabs.setCurrentWidget(window.strain)
    window._select_set(next(i for i in window.sets if i.kind == "veins"))
    window._type_cone("long", 50)
    window._type_cone("short", 30)
    window._select_set(next(i for i in window.sets if i.kind == "centres"))
    window._show_ellipse(Ellipse.of(1.7, 20, 1.1))
    window.tabs.setCurrentWidget(window.map)
    area = window.map_panel
    area.set_picture(Background("map", np.random.default_rng(1).random((40, 50, 3)),
                                ("43°02'W", "42°58'W", "22°31.5'S", "22°28.5'S")))
    area.controls["strength"].setValue(50)
    area.new_diagram(-43.0, -22.5, "geographic")
    window._select_set(next(i for i in window.sets if i.kind == "faults"))
    window.tabs.setCurrentWidget(window.faults)


def looks(window):
    """Results, pixels and table of each tab."""
    found = {}
    for i in range(window.tabs.count()):
        window.tabs.setCurrentIndex(i)
        plot = window.tabs.currentWidget()
        plot.figure.set_size_inches(7, 6)
        plot.canvas.draw()
        found[window.tabs.tabText(i)] = (
            window.results.toPlainText(), np.asarray(plot.canvas.buffer_rgba()).copy())
    return found


def test_project_keeps_all_the_work(window, app, tmp_path, monkeypatch):
    fill_window(window)
    path = tmp_path / "work.pyfabric"
    before = [window.list.item(i).text().replace(" *", "") for i in range(len(window.sets))]
    window.save_project(path)
    assert not window.errors and window.message.text() == "Project saved: work.pyfabric"
    assert window.windowTitle().endswith("work.pyfabric")
    assert [window.list.item(i).text() for i in range(len(window.sets))] == before
    other = Window()
    monkeypatch.setattr(other, "show_error", window.errors.append)
    other.show()
    other.open(path)
    assert not window.errors and other._may_leave("Quit")
    assert other.tabs.currentWidget() is other.faults and other.selected.kind == "faults"
    assert other._snapshot()[0] == window._snapshot()[0]
    assert other._project_state() == window._project_state()
    assert [other.list.item(i).text() for i in range(len(other.sets))] == before
    expected, found = looks(window), looks(other)
    for tab, (text, pixels) in expected.items():
        assert found[tab][0] == text, tab
        assert found[tab][1].shape == pixels.shape
        # The picture has 256 levels in the file.
        assert abs(found[tab][1].astype(int) - pixels).max() <= (1 if tab == "Map" else 0), tab
    item = next(i for i in other.sets if i.name == "outcrops, schist")
    assert item.declination == -21.5 and item.whole.extra[0, 0] == "11" and item.total == 25
    assert other._may_leave("Quit")  # looking is not a change
    other.close()


def test_every_example_opens_again_without_changes(window, tmp_path):
    for name, kind in (("lineation.csv", "lines"), ("lineaments.csv", "directions"),
                       ("outlines.csv", "outlines"), ("markers.csv", "line pairs"),
                       ("ellipsoids.csv", "ellipsoids"), ("fold_upper.csv", "boundary")):
        window.add_set(read_data(file(name), kind, **(
            {"columns": {"azimuth": "azimuth", "length": "length"}}
            if name == "lineaments.csv" else {})))
        window.save_project(tmp_path / "a.pyfabric")
        old = window.sets[-1]
        window.open_project(tmp_path / "a.pyfabric")
        assert window.sets[-1] is not old and window.sets[-1].columns == old.columns
        np.testing.assert_array_equal(window.sets[-1].values, old.values)
    window.new_set("centres")
    window.save_project()
    window.open_project(tmp_path / "a.pyfabric")
    assert len(window.sets[-1]) == 0 and not window.errors and not window.questions


def test_questions_before_losing_a_project(window, tmp_path):
    path = tmp_path / "a.pyfabric"
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    window._change(lambda item: item.add("110/20"))
    assert window.list.item(0).text().endswith("*")
    window.save_project(path)
    assert not window.list.item(0).text().endswith("*") and window._may_leave("Quit")
    window.rose_panel.controls["fill"].setChecked(False)  # an option is also a change
    window.answer = False
    assert not window._may_leave("Quit")
    assert window.questions == ["Quit without saving the changes in the project a.pyfabric?"]
    window.rose_panel.controls["fill"].setChecked(True)
    assert window._may_leave("Quit") and len(window.questions) == 1
    window.undo()
    assert not window._may_leave("Quit") and window.list.item(0).text().endswith("*")
    window.open_project(path)
    assert "Open another project without saving" in window.questions[-1] and len(window.selected) == 1
    window.answer = True
    window.open_project(path)
    assert len(window.selected) == 2
    window.close_all()
    assert not window.sets and window.project is None and "a.pyfabric" not in window.windowTitle()
    window.add_set(DataSet("b", "planes", [[120, 30]]))
    window.answer = False
    window.open_project(path)
    assert "closes the data that are open" in window.questions[-1] and window.sets[0].name == "b"


def test_close_all_goes_back_to_the_usual_options(window):
    usual = window._project_state()
    fill_window(window)
    window.close_all()
    assert window._project_state() == usual and not window.sets
    assert not window.close_all_action.isEnabled() and not window.stereonet_panel.levels.text()


def test_projects_that_are_not_valid(window, tmp_path):
    good = tmp_path / "good.pyfabric"
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    window.save_project(good)
    with zipfile.ZipFile(good) as opened:
        state = json.loads(opened.read("project.json"))

    def attempt(text):
        path = tmp_path / "bad.pyfabric"
        with zipfile.ZipFile(path, "w") as made:
            made.writestr("project.json", text)
        window.errors.clear()
        window.open_project(path)
        assert window.sets[0].name == "a" and window.project.name == "good.pyfabric"
        return window.errors[0]

    assert "newer than this one" in attempt(json.dumps({**state, "format": 99}))
    for change in ({"program": "x"}, {"sets": [{}]}, {"options": 3}, {"map": None},
                   {"view": {**state["view"], "selected": 7}},
                   {"sets": [{**state["sets"][0], "values": [[120, 95]]}]},
                   {"sets": [{**state["sets"][0], "used": []}]}):
        assert "damaged" in attempt(json.dumps({**state, **change}))
    assert "damaged" in attempt("{")
    # Options that are not known are the usual ones.
    state["options"]["rose"].update(style="x", interval="wide", fill="no", new=1)
    assert not [e for e in (attempt_ok(window, tmp_path, state),) if e]
    assert window.rose_panel.options.style == "block"
    (tmp_path / "text.pyfabric").write_text("not a zip")
    window.errors.clear()
    for name in ("text.pyfabric", "missing.pyfabric"):
        window.open_project(tmp_path / name)
    assert "not a project" in window.errors[0] and "missing" in window.errors[1]


def attempt_ok(window, folder, state):
    path = folder / "ok.pyfabric"
    with zipfile.ZipFile(path, "w") as made:
        made.writestr("project.json", json.dumps(state))
    window.errors.clear()
    window.open_project(path)
    return window.errors


def test_an_error_does_not_lose_the_file(window, tmp_path, monkeypatch):
    path = tmp_path / "a.pyfabric"
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    window.save_project(path)
    before = path.read_bytes()

    def fail(*_):
        raise OSError("disk full")

    monkeypatch.setattr(project_file, "_picture", fail)
    window.map_panel.set_picture(Background("a", np.zeros((2, 2))))
    window.save_project()
    assert window.errors == ["disk full"]
    window.answer = False
    assert not window._may_leave("Quit")  # it is not saved
    assert path.read_bytes() == before and [p.name for p in tmp_path.iterdir()] == ["a.pyfabric"]


def test_the_folder_of_the_user_is_not_in_the_project(window, tmp_path):
    inside, outside = tmp_path / "work" / "data", tmp_path / "private"
    for folder in (inside, outside):
        folder.mkdir(parents=True)
        (folder / "a.csv").write_text("dip_direction,dip\n120,30\n")
        window.add_set(read_data(folder / "a.csv", "planes"))
    path = tmp_path / "work" / "a.pyfabric"
    window.save_project(path)
    with zipfile.ZipFile(path) as made:
        text = made.read("project.json").decode()
    assert "private" not in text and str(tmp_path) not in text and '"data/a.csv"' in text
    window.open_project(path)
    assert window.sets[0].path == (inside / "a.csv").resolve() and window.sets[1].path is None


@pytest.mark.parametrize("pixels", [
    np.arange(256, dtype=np.uint8).reshape(16, 16), np.random.default_rng(0).random((5, 6, 4)),
    np.array([[0, 1000], [500, 2000]], dtype=np.uint16)])
def test_pictures_of_a_project(tmp_path, pixels):
    project_file.write_project(tmp_path / "a.pyfabric", {}, [], pixels)
    _, _, found = project_file.read_project(tmp_path / "a.pyfabric")
    low, high = (0, 1) if pixels.dtype.kind == "f" else (0, pixels.max())
    np.testing.assert_allclose(found, (pixels - low) / (high - low), atol=0.0021)


def test_recent_files(window, tmp_path):
    menu = window.recent.menu
    assert not menu.isEnabled()
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    for i in range(12):
        window.save_project(tmp_path / f"{i}.pyfabric")
    assert [Path(p).name for p in window.recent.paths()] == [
        f"{i}.pyfabric" for i in range(11, 1, -1)]
    assert menu.isEnabled() and len(menu.actions()) == 12
    assert menu.actions()[0].text().startswith("11.pyfabric")
    menu.actions()[3].trigger()
    assert window.project.name == "8.pyfabric" and window.recent.paths()[0].endswith("8.pyfabric")
    (tmp_path / "11.pyfabric").unlink()
    menu.actions()[1].trigger()
    assert "not there" in window.errors[0] and len(window.recent.paths()) == 9
    assert Window().recent.paths() == window.recent.paths()  # after closing the program
    menu.actions()[-1].trigger()
    assert not window.recent.paths() and not menu.isEnabled()


def test_appearance(window, app, monkeypatch):
    used = []
    hints = type("Hints", (), {"setColorScheme": lambda _, scheme: used.append(scheme.name),
                               "colorScheme": lambda _: QtCore.Qt.ColorScheme.Light})()
    monkeypatch.setattr(QtWidgets.QApplication, "styleHints", lambda *_: hints)
    settings.use_appearance(app)
    assert used == ["Unknown"]  # it follows the system
    window.settings_action.trigger()
    box = window.settings.appearance
    assert window.settings.isVisible() and box.currentText() == "Follow the system"
    choose(box, "dark")
    assert used[-1] == "Dark" and settings.appearance() == "dark"
    assert Window().settings.appearance.currentData() == "dark"  # after closing the program
    choose(box, "light")
    choose(box, "system")
    assert used[1:] == ["Dark", "Light", "Unknown"]
    settings.store().setValue("appearance", "blue")
    assert settings.appearance() == "system"
    assert window.settings_action.menuRole() == QtGui.QAction.MenuRole.NoRole
    window.settings.close()


def test_icons_follow_the_colours(window, app):
    def level():
        picture = window.stereonet.toolbar._actions["home"].icon().pixmap(24, 24).toImage()
        colours = [picture.pixelColor(x, y) for x in range(picture.width())
                   for y in range(picture.height())]
        return np.mean([c.lightness() for c in colours if c.alpha() > 200])

    usual = app.palette()
    try:
        for colour, dark in (("#202020", True), ("#f0f0f0", False)):
            app.setPalette(QtGui.QPalette(QtGui.QColor(colour)))
            app.processEvents()
            assert (level() > 128) == dark
    finally:
        app.setPalette(usual)


def test_names_of_projects_in_the_dialogs(window, tmp_path, monkeypatch):
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                        lambda *_: (str(tmp_path / "trabalho 1.2"), ""))
    window.save_project()  # asks the name the first time
    assert (tmp_path / "trabalho 1.2.pyfabric").exists()
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", None)
    window.save_project()
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileNames",
                        lambda *_: ([str(tmp_path / "trabalho 1.2.pyfabric")], ""))
    window.close_all()
    window.choose_files()
    assert window.project.name == "trabalho 1.2.pyfabric" and not window.errors


DECLINED = [("foliation.csv", "planes", [0]), ("lineation.csv", "lines", [0]),
            ("fractures.csv", "directions", [0]), ("faults.csv", "faults", [0, 2]),
            ("veins.csv", "veins", [0])]


@pytest.mark.parametrize("name, kind, columns", DECLINED)
def test_declination_of_a_data_set(app, tmp_path, name, kind, columns):
    item = read_data(file(name), kind)
    measured = item.values.copy()
    others = [i for i in range(measured.shape[1]) if i not in columns]
    item.set_declination(-21.5)
    np.testing.assert_allclose(item.values[:, columns], (measured[:, columns] - 21.5) % 360)
    assert (item.values[:, others] == measured[:, others]).all()
    # The saved file tells the correction, which is not repeated.
    path = tmp_path / "true.csv"
    item.save(path)
    dialog = OpenDialog(path)
    assert "already corrected for 21.5° W" in dialog.message.text()
    assert not dialog.declination.isEnabled() and dialog.declination.value() == -21.5
    dialog.accept()
    again = dialog.result_sets[0]
    assert again.declination == -21.5
    np.testing.assert_allclose(again.values, item.values, atol=2e-5)
    # A new value replaces the previous one, and 0 brings back the measured azimuths.
    again.set_declination(10)
    np.testing.assert_allclose(again.values[:, columns], (measured[:, columns] + 10) % 360, atol=2e-5)
    again.set_declination(0)
    np.testing.assert_allclose(again.values, measured, atol=2e-5)
    # Without a correction, the file has only the measurements.
    again.save(path)
    assert "declination" not in path.read_text(encoding="utf-8-sig")
    item.undo()
    assert item.declination == 0 and (item.values == measured).all()


@pytest.mark.parametrize("name, kind", [("ellipses.csv", "ellipses"), ("fold_upper.csv", "boundary")])
def test_data_without_azimuths_have_no_declination(app, name, kind):
    with pytest.raises(ValueError, match="no azimuths"):
        read_data(file(name), kind).set_declination(5)
    dialog = OpenDialog(file(name))
    assert not dialog.form.isRowVisible(dialog.declination)
    dialog.accept()
    assert dialog.result_sets[0].kind == kind


def test_open_with_declination(app):
    dialog = OpenDialog(file("foliation.csv"))
    assert dialog.form.isRowVisible(dialog.declination)
    dialog.declination.degrees.setValue(21.5)
    dialog.accept()
    assert not dialog.result_sets and "E or W" in dialog.message.text()
    dialog.declination.side.setCurrentText("W")
    dialog.accept()
    item = dialog.result_sets[0]
    assert item.changed and item.declination == -21.5
    assert str(mean_orientation(item.data).mean) == "102.5/28.8"
    dialog = OpenDialog(file("stations.csv"))
    dialog.declination.show_value(3)
    dialog.accept()
    planes, lines = dialog.result_sets
    assert planes.declination == lines.declination == 3
    np.testing.assert_allclose(planes.values[:, 2:], map_sets()[0].values[:, 2:])  # places


def test_open_a_file_with_two_declinations(app, tmp_path):
    path = tmp_path / "joined.csv"
    path.write_text("dip_direction,dip,declination_applied\n120,30,-21.5\n118,33,\n")
    dialog = OpenDialog(path)
    assert "same number in every row" in dialog.message.text()
    assert dialog.declination.isEnabled() and dialog.declination.value() == 0


def test_declination_window(window):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    window.add_set(read_data(file("lineation.csv"), "lines"))
    window.add_set(strain_set("ellipses"))
    window.tabs.setCurrentWidget(window.stereonet)
    window.list.setCurrentRow(0)
    tool = window.declination
    tool.open_beside()
    assert tool.data.count() == 2 and tool.data.currentData() is window.sets[0]
    assert "declination" not in window.results.toPlainText()
    tool.box.degrees.setValue(21.5)
    tool.button.click()
    assert "E or W" in tool.message.text() and not window.sets[0].declination
    tool.box.side.setCurrentText("W")
    tool.button.click()
    assert "Applied now: 21.5° W" in tool.message.text()
    results = window.results.toPlainText()
    assert "Mean orientation: 102.5/28.8" in results
    assert "applied: foliation 21.5° W" in results and "Not applied: lineation" in results
    assert "ellipses" not in results
    assert "true north" in window.entry.placeholderText()
    tool.button.click()  # the same value again does nothing
    assert "Mean orientation: 102.5/28.8" in window.results.toPlainText()
    window.undo()
    assert "Mean orientation: 124/28.8" in window.results.toPlainText()
    assert "true north" not in window.entry.placeholderText()
    assert tool.box.value() == 0 and "none" in tool.message.text()


def test_calculations_keep_the_declination():
    planes = read_data(file("foliation.csv"), "planes")
    planes.set_declination(-21.5)
    assert rotated_set(planes, Line(40, 10), 20).declination == -21.5
    assert planes.part(True).declination == -21.5
    groups = group_sets(planes, find_clusters(planes.data))
    assert {group.declination for group in groups} == {-21.5}
    result = calculate("intersection", planes, Plane(10, 80))
    assert result.data_set("a").declination == -21.5 and "declination" not in result.note
    result = calculate("intersection", planes, read_data(file("foliation.csv"), "planes"))
    assert "not the same" in result.note and result.data_set("a").declination == 0


def test_close_and_enter_in_the_small_windows(window):
    from PySide6.QtTest import QTest
    window.add_set(random_set("planes", 5))
    mouse(window, "button_press_event", 0, 0, 1)
    calculator, rotation = window.calculator, window.rotation
    for tool in (calculator, rotation):
        tool.open_beside()
        assert tool.isVisible()
    enter = QtCore.Qt.Key.Key_Return
    calculator.first.text.setText("120/30")
    QTest.keyClick(calculator.first.text, enter)
    assert calculator.isVisible() and calculator.first.text.text() == "120/30"
    rotation.axis.setText("30/0")
    rotation.angle.setText("-30")
    QTest.keyClick(rotation.angle, enter)
    assert len(window.sets) == 2 and rotation.axis.text() == "30/0"
    for tool in (calculator, rotation):
        tool.close_button.click()
        assert not tool.isVisible()
    calculator.open_beside()
    assert calculator.first.text.text() == "120/30"  # opens again as it was


def test_groups_as_new_data_sets(window):
    window.add_set(read_data(file("joints.csv"), "planes"))
    controls = window.stereonet_panel.controls
    assert not window.stereonet_panel.groups.isEnabled()
    controls["clusters"].setChecked(True)
    controls["cluster_density"].setValue(3)
    assert "3 × an even distribution" in window.results.toPlainText()
    groups = len(find_clusters(window.selected.data, 3).groups)
    window.stereonet_panel.groups.click()
    assert len(window.sets) == groups + 2 and not controls["clusters"].isChecked()
    assert [item.visible for item in window.sets] == [False] + [True] * (groups + 1)
    assert window.list.item(0).checkState() == QtCore.Qt.CheckState.Unchecked


def test_fabric_tab(window):
    window.add_set(read_data(file("fold.csv"), "planes"))
    window.tabs.setCurrentWidget(window.fabric)
    assert "Woodcock: K" in window.results.toPlainText()
    choose(window.fabric_panel.controls["diagram"], "significance")
    assert "Not random" in window.results.toPlainText()
    window.list.item(0).setCheckState(QtCore.Qt.CheckState.Unchecked)
    assert not window.fabric.figure.axes and "Check the data" in window.results.toPlainText()


@pytest.mark.parametrize("extension", ["png", "svg", "pdf"])
def test_save_figure(window, tmp_path, extension):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    path = tmp_path / f"figure.{extension}"
    window.save_figure(path)
    assert path.stat().st_size > 5000 and not window.errors
    window.save_figure(tmp_path / "figure.xyz")
    assert len(window.errors) == 1


def test_message_without_pyside(tmp_path):
    code = ("import sys; sys.modules['PySide6'] = None\n"
            "from pyfabric.gui.__main__ import main\nmain()")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            cwd=os.path.join(DATA, ".."))
    assert result.returncode == 1 and "requirements-gui.txt" in result.stderr


@pytest.mark.parametrize("name", ["pyproj", "shapefile"])
def test_message_without_a_new_library(name):
    result = subprocess.run(
        [sys.executable, "-c", f"import sys; sys.modules['{name}'] = None\nimport pyfabric"],
        capture_output=True, text=True, cwd=os.path.join(DATA, ".."))
    assert result.returncode == 1 and "pip install -r requirements.txt" in result.stderr


def test_core_does_not_need_the_window():
    code = "import sys, pyfabric, pyfabric.gui.plots; assert 'PySide6' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True, cwd=os.path.join(DATA, ".."))


# Faults


def faults_set():
    return read_data(file("faults.csv"), "faults")


def fault_mouse(window, line, button=1):
    canvas, net = window.faults.canvas, window.fault_net
    canvas.draw()
    x, y = project(line, net.projection, net.hemisphere)
    px, py = net.ax.transData.transform((float(x), float(y)))
    canvas.callbacks.process("button_press_event", MouseEvent(
        "button_press_event", canvas, px, py, button=button))


def pole(item, row):
    return Line.from_vector(item.data.plane.vector[row])


def test_faults_table_values():
    item = DataSet("a", "faults")
    item.add("120/60 110/58 normal")
    item.add("120/60 110/-58")  # as in Fabric8
    item.add("120/60 110/58 reverse")
    np.testing.assert_array_equal(item.values[:, 4], [-1, -1, 1])
    item.set_value(2, 4, "Normal")
    assert item.text(2, 4) == "normal" and item.text(0, 1) == "60"
    for text in ("120/60", "120/60 110/58", "120/60 110/58 up", "120/60 030/-0 x y"):
        with pytest.raises(ValueError):
            item.add(text)
    with pytest.raises(ValueError, match="normal"):
        item.set_value(0, 4, "sideways")
    assert len(item) == 3


def test_unchecked_faults_are_kept_and_can_be_undone():
    item = faults_set()
    original = item.values.copy()
    item.set_used(3, False)
    assert len(item.used_data) == 39 and not item.changed
    np.testing.assert_array_equal(item.values, original)
    item.remove([0])
    assert not item.used[2] and item.used.sum() == 38  # the mark follows its fault
    item.add("120/60 110/58 normal")
    assert item.used[-1] and len(item.used) == len(item)
    for _ in range(3):
        item.undo()
    assert item.used.all() and not item.can_undo
    np.testing.assert_array_equal(item.values, original)


@pytest.mark.parametrize("method", ["iteration", "eigenvalues", "direct"])
def test_stress_of_the_window_is_that_of_the_library(method):
    item, faults = faults_set(), read_faults(file("faults.csv"))
    keep = np.arange(40) != 3
    item.set_used(3, False)
    stress = solve_stress(item, FaultOptions(method=method))
    dihedra = right_dihedra(faults[keep])
    expected = stress_ratio(faults[keep], dihedra.sigma1, dihedra.sigma3, method)
    assert angle_between(stress.axes[0], dihedra.sigma1) < 0.01
    assert stress.ratio == pytest.approx(expected.ratio, abs=1e-9)
    np.testing.assert_allclose(stress.deviations[keep], expected.deviations, atol=1e-6)
    assert len(stress.deviations) == 40
    typed = solve_stress(item, FaultOptions(method="typed", ratio=expected.ratio))
    np.testing.assert_allclose(typed.deviations, stress.deviations, atol=1e-6)
    assert f"fluctuation {expected.fluctuation:.1f}°" in typed.report


def test_given_axes():
    item = faults_set()
    options = FaultOptions(axes_from="given", sigma1=Line(30, 0), sigma3=Line(120, 0))
    stress = solve_stress(item, options)
    assert stress.ratio == pytest.approx(0.4, abs=0.05)  # the data were made with 0.4
    assert "moved" not in stress.report
    options.sigma3 = Line(130, 0)
    assert "σ3 was moved by 10°" in solve_stress(item, options).report
    options.sigma3 = Line(40, 0)
    stress = solve_stress(item, options)
    assert "must be perpendicular" in stress.report and stress.deviations is None
    options.sigma3 = None
    assert "give σ1 and σ3" in solve_stress(item, options).report


def test_faults_against_the_expected_sense():
    item = faults_set()
    item.values[5, 4] *= -1
    stress = solve_stress(item, FaultOptions(
        axes_from="given", sigma1=Line(30, 0), sigma3=Line(120, 0), method="typed", ratio=0.4))
    assert np.flatnonzero(~stress.sense_agrees).tolist() == [5]
    assert "1 of 40 faults moved against" in stress.report


def test_inversion_in_the_tab_faults():
    item, faults = faults_set(), read_faults(file("faults.csv"))
    expected = stress_inversion(faults, margins=True)
    options = FaultOptions(axes_from="inversion", margins=True)
    stress = solve_stress(item, options)
    assert stress.report == str(expected).replace("\n", "\n\n") and stress.ratio == expected.ratio
    options.method = "direct"  # the margin of R is only for the iteration
    report = solve_stress(item, options).report
    assert "95% margins" in report and "R from" not in report
    options.diagram = "dihedra"
    assert "compression in at most" in solve_stress(item, options).report
    for row in range(36):
        item.set_used(row, False)
    for diagram in DIAGRAMS:
        options.diagram = diagram
        report = draw_faults(Figure(), item, options)[1]
        assert ("at least 5 faults are needed, got 4" in report) == (diagram != "kinematic")


def test_inversion_in_the_window(window):
    window.add_set(faults_set())
    panel, results = window.faults_panel, window.results
    controls = panel.controls
    assert not controls["margins"].isEnabled() and controls["margins"].toolTip()
    choose(controls["axes_from"], "inversion")
    assert "Linear inversion of 40 faults" in results.toPlainText()
    assert "95% margins" not in results.toPlainText()
    controls["margins"].setChecked(True)
    assert "95% margins" in results.toPlainText()
    inversion = stress_inversion(read_faults(file("faults.csv")))
    assert angle_between(panel.options.sigma1, inversion.sigma1) < 1e-4
    state = panel.state()
    assert state["axes_from"] == "inversion" and state["margins"] is True
    choose(controls["diagram"], "kinematic")
    assert "strain, not stress" in results.toPlainText()
    assert not any(button.isEnabled() for button in panel.place_buttons.values())
    choose(controls["diagram"], "striations")
    panel.set_axis("sigma1", Line(30, 5))  # sigma 3 stays that of the inversion
    assert panel.options.axes_from == "given" and not controls["margins"].isEnabled()
    assert "95% margins" not in results.toPlainText()
    panel.restore(state)
    assert panel.options.axes_from == "inversion" and panel.options.margins


@pytest.mark.parametrize("given", [True, False])
def test_projects_from_before_the_inversion(app, given):
    panel = FaultPanel()
    panel.restore({"given": given, "sigma1": [30, 5], "sigma3": [120, 0]})
    assert panel.options.axes_from == ("given" if given else "dihedra")
    assert (panel.options.sigma1 is not None) == given


@pytest.mark.parametrize("axes_from", ["dihedra", "inversion"])
@pytest.mark.parametrize("diagram", DIAGRAMS)
def test_fault_diagrams(diagram, axes_from):
    item, figure = faults_set(), Figure()
    options = FaultOptions(diagram, second=True, axes_from=axes_from, margins=True)
    net, report = draw_faults(figure, item, options)
    assert (net is not None) == (diagram in ON_NET) and len(figure.axes) >= 1
    assert "n = 40" in report
    for row in range(40):
        item.set_used(row, False)
    _, report = draw_faults(figure, item, options)
    assert "No fault is checked" in report
    assert draw_faults(figure, None, options) == (None, "")
    assert "select a data set of faults" in draw_faults(figure, random_set("planes", 5), options)[1]


def test_large_correction_is_reported():
    item = DataSet("a", "faults", [[120, 60, 300, 40, 1], [120, 60, 120, 60, 1]])
    assert "1 striation(s) more than 20°" in draw_faults(Figure(), item, FaultOptions())[1]


def test_faults_in_the_other_diagrams():
    item = faults_set()
    assert "tab Faults" in draw_stereonet(Figure(), [item], item, StereonetOptions())[1]
    item.set_used(0, False)
    assert "strikes of faults, n = 39" in draw_rose(Figure(), [item], RoseOptions())[1]


def test_open_faults(app, tmp_path):
    dialog = OpenDialog(file("faults.csv"))
    dialog.accept()
    assert dialog.result_sets[0].kind == "faults" and not dialog.notes
    np.testing.assert_allclose(
        dialog.result_sets[0].data.slip, read_faults(file("faults.csv")).slip)
    path = tmp_path / "a.csv"
    path.write_text("strike,dip,trend,plunge\n30,60,110,58\n")
    dialog = OpenDialog(path)
    assert dialog.kind.currentData() == "faults"
    dialog.accept()
    assert not dialog.result_sets  # the side of the dip is missing
    dialog.right_hand.setChecked(True)
    dialog.accept()
    assert dialog.result_sets[0].values[0, 0] == 120
    assert "read as reverse" in dialog.notes[0]


def test_uncheck_faults_in_the_window(window):
    window.add_set(faults_set())
    item, model, panel = window.selected, window.table, window.faults_panel
    assert window.tabs.currentWidget() is window.faults
    assert model.columnCount() == 6 and model.index(0, 5).data().endswith("°")
    fault_mouse(window, pole(item, 0))
    assert item.used.all()  # only in the Hoeppener diagram
    choose(panel.controls["diagram"], "hoeppener")
    fault_mouse(window, pole(item, 0))
    row = int(np.flatnonzero(~item.used)[0])
    assert angle_between(pole(item, row), pole(item, 0)) < 0.5
    assert "39/40" in window.list.currentItem().text() and "1 unchecked" in \
        window.results.toPlainText()
    fault_mouse(window, pole(item, 0))
    assert item.used.all()
    role = QtCore.Qt.ItemDataRole.CheckStateRole
    model.setData(model.index(7, 0), QtCore.Qt.CheckState.Unchecked.value, role)
    assert not item.used[7]
    window.undo_action.trigger()
    assert item.used[7]


def test_place_the_axes_with_the_mouse(window):
    window.add_set(faults_set())
    panel = window.faults_panel
    assert panel.axes["sigma1"].text() and panel.options.axes_from == "dihedra"
    for field, line in (("sigma1", Line(30, 5)), ("sigma3", Line(120, 0))):
        panel.place_buttons[field].click()
        assert panel.place == field
        fault_mouse(window, line)
        assert panel.place is None and panel.options.axes_from == "given"
        assert angle_between(getattr(panel.options, field), line) < 0.01
    assert panel.axes["sigma1"].text() == "30.0/5.0" and "Axes given" in \
        window.results.toPlainText()
    panel.axes["sigma1"].setText("40/10")
    panel.axes["sigma1"].editingFinished.emit()
    assert str(panel.options.sigma1) == "040/10"
    panel.axes["sigma1"].setText("40/100")
    panel.axes["sigma1"].editingFinished.emit()
    assert str(panel.options.sigma1) == "040/10" and panel.axes["sigma1"].toolTip()
    panel.place_buttons["sigma3"].click()
    axes = window.fault_net.ax
    for distance, placed in ((1.2, False), (1.02, True)):  # a little outside is the edge
        x, y = distance * np.sin(np.radians(130)), distance * np.cos(np.radians(130))
        canvas = window.faults.canvas
        canvas.draw()
        canvas.callbacks.process("button_press_event", MouseEvent(
            "button_press_event", canvas, *axes.transData.transform((x, y)), button=1))
        assert (panel.place is None) == placed
    assert angle_between(panel.options.sigma3, Line(130, 0)) < 0.01
    choose_index = panel.controls["axes_from"].findData("dihedra")
    panel.controls["axes_from"].setCurrentIndex(choose_index)
    assert panel.axes["sigma1"].text().startswith("209.7")


def test_typed_ratio(window):
    window.add_set(faults_set())
    panel = window.faults_panel
    box = panel.controls["ratio"]
    assert not box.isEnabled() and box.value() == pytest.approx(0.39)
    choose(panel.controls["method"], "typed")
    assert box.isEnabled()
    box.setValue(0.8)
    assert "R = 0.80 (typed)" in window.results.toPlainText()


def test_save_checked_and_unchecked_faults(window, tmp_path):
    assert not window.part_actions[0].isEnabled()
    window.add_set(faults_set())
    assert window.part_actions[0].isEnabled()
    item = window.selected
    item.set_used(3, False)
    for used, n in ((True, 39), (False, 1)):
        path = tmp_path / f"{used}.csv"
        window.save_data(path, used=used)
        again = read_data(path, "faults")
        assert len(again) == n
        np.testing.assert_allclose(again.data.slip, item.data[item.used == used].slip, atol=1e-6)
    assert len(item) == 40


def test_theoretical_striation_window(window):
    tool = window.striation
    tool.open_beside()
    for source, text in ((tool.sigma1, "30/0"), (tool.sigma3, "120/0"), (tool.planes, "75/60")):
        source.text.setText(text)
    tool.ratio.setValue(0.4)
    expected = theoretical_striations(Plane(75, 60), Line(30, 0), Line(120, 0), 0.4)
    assert tool.table.item(0, 1).text() == str(expected.striation)
    tool.add.click()
    assert window.selected.kind == "faults" and window.tabs.currentWidget() is window.faults
    np.testing.assert_allclose(window.selected.data.slip[0], expected.slip, atol=1e-6)
    tool.planes.text.setText("30/90")  # perpendicular to σ1: no shear stress
    assert "no shear stress" in tool.message.text() and not tool.add.isEnabled()


def test_stress_on_a_plane_window(window):
    tool = window.mohr
    tool.open_beside()
    for field, text in zip(tool.fields, ("100", "20", "30")):
        field.setText(text)
    normal, shear = stress_on_plane(100, 20, 30)
    assert f"{normal:.1f}" in tool.message.text() and f"{shear:.1f}" in tool.message.text()
    tool.fields[1].setText("200")
    assert "decreasing order" in tool.message.text() and not tool.figure.axes


def test_decimal_point_in_any_system(app):
    from PySide6.QtTest import QTest
    system = QtCore.QLocale()
    QtCore.QLocale.setDefault(QtCore.QLocale("pt_BR"))
    try:
        window = Window()
        boxes = window.findChildren(QtWidgets.QDoubleSpinBox)
        assert len(boxes) >= 4
        for box in boxes:
            if box.text() == box.specialValueText() != "":  # no value yet
                box.setValue(1)
            assert "," not in box.text() and ("." in box.text()) == (box.decimals() > 0)
        box = window.striation.ratio
        for text in ("0.35", "0,45"):
            box.selectAll()
            QTest.keyClicks(box, text)
            QTest.keyClick(box, QtCore.Qt.Key.Key_Return)
            assert box.value() == float(text.replace(",", "."))
            assert box.text() == text.replace(",", ".")
        window.deleteLater()
    finally:
        QtCore.QLocale.setDefault(system)


# Folds


def test_quarter_folds_in_the_window_are_those_of_the_library():
    item = read_data(file("quarter_folds.csv"), "folds")
    expected = read_folds(file("quarter_folds.csv"))
    assert item.values.shape == (4, 7) and item.data == expected
    plot, report = draw_folds(Figure(), [item], FoldOptions())
    np.testing.assert_allclose(plot.points, [(s.b3, s.b1) for s in expected])
    assert all(str(shape) in report for shape in expected)
    item.visible = False
    assert draw_folds(Figure(), [item], FoldOptions())[0] is None


def test_isogons_and_thickness():
    upper, lower = (read_data(file(f"fold_{side}.csv"), "boundary")
                    for side in ("upper", "lower"))
    options = FoldOptions("isogons")
    assert "need two boundaries: open" in draw_folds(Figure(), [upper], options)[1]
    options.upper, options.lower = choose_layer(find_layers([lower, upper]), None, None)
    assert options.upper is upper and options.lower is lower
    isogons, report = draw_folds(Figure(), [upper, lower], options)
    expected = dip_isogons(upper.values, lower.values)
    np.testing.assert_allclose(isogons.ratios, expected.ratios)
    assert str(expected) in report
    typed = DataSet("typed", "thicknesses", [[60, 1.1], [0, 2], [30, 1.8]])
    options.diagram, figure = "thickness", Figure()
    plot, report = draw_folds(figure, [upper, lower, typed], options)
    assert len(plot.ax.lines) == 5  # two of the classes, two limbs and the typed one
    np.testing.assert_allclose(plot.ax.lines[-1].get_xydata(), [[0, 1], [30, 0.9], [60, 0.55]])
    typed.remove([1])
    assert "at the hinge" in draw_folds(figure, [typed], options)[1]
    options.step = 10
    options.upper = DataSet("flat", "boundary", [[0, 0], [1, 1], [2, 2]])
    options.diagram = "isogons"
    assert "must have one hinge" in draw_folds(figure, [], options)[1]
    # Only the layer is drawn, and not the other boundaries
    others = [DataSet(f"other {i}", "boundary", [[0, i], [1, i]]) for i in range(3)]
    options.lower = lower
    draw_folds(figure, [options.upper, lower, *others], options)
    assert len(figure.axes[0].lines) == 2


def test_automatic_smoothing_is_reported():
    x = np.linspace(-90, 90, 121)
    points = np.column_stack([x, 60 * np.cos(np.radians(x))])
    noise = np.random.default_rng(3).normal(0, 0.1, (2, len(x), 2))
    options = FoldOptions("isogons", DataSet("a", "boundary", points + noise[0]),
                          DataSet("b", "boundary", points + noise[1] - [0, 20]))
    isogons, report = draw_folds(Figure(), [], options)
    assert f"Smoothed automatically: up to {isogons.tolerance:g} from the points" in report


@pytest.mark.parametrize("name, expected", [
    ("fold 1, upper", ("fold 1", "upper")), ("fold_lower", ("fold", "lower")),
    ("Topo_camada2", ("camada2", "upper")), ("a base b", ("a b", "lower")),
    ("supper", ("supper", None)), ("upper", ("", "upper"))])
def test_side_in_the_name(name, expected):
    assert layer_and_side(name) == expected


def boundary(name, height=0):
    return DataSet(name, "boundary", [[0, height], [1, height + 1], [2, height]])


def test_only_boundaries_of_the_same_layer_are_paired():
    a, b, c, d = (boundary(name) for name in (
        "fold 1, upper", "fold 1, lower", "fold 2, upper", "fold 2, lower"))
    layers = find_layers([a, c, d, b])
    assert [(name, x, y) for name, x, y in layers] == [("fold 1", a, b), ("fold 2", c, d)]
    for wrong in ([a, c], [b, d], [a, d], [c, b], [a], []):
        assert find_layers(wrong) == []
    b.visible = False
    assert [name for name, _, _ in find_layers([a, b, c, d])] == ["fold 2"]
    b.visible = True
    assert choose_layer(layers, None, None) == (c, d)
    assert choose_layer(layers, a, b) == (a, b)
    assert choose_layer(layers, a, b, recent=d) == (c, d)
    assert choose_layer(layers, a, d) == (c, d)
    # The same file opened twice, and other names.
    names = [name for name, _, _ in find_layers([a, b, boundary(a.name), boundary(b.name)])]
    assert names == ["fold 1", "fold 1 (2)"]
    x, y = boundary("x"), boundary("y", 5)
    assert find_layers([x, y])[0][1:] == (y, x)
    assert find_layers([x, y, boundary("z")]) == [] == find_layers([a, x])


def test_layers_of_a_section():
    sets = [boundary(name, -5 * i) for i, name in enumerate("abcd")]
    for item in sets:
        item.section = "s"
    a, b, c, d = sets
    assert find_layers(sets) == [("a and b", a, b), ("b and c", b, c), ("c and d", c, d)]
    assert find_layers(sets[::-1])[0] == ("c and d", c, d)  # from the bottom to the top
    b.visible = False  # a and c are not the two sides of a layer
    assert find_layers(sets) == [("c and d", c, d)]
    b.visible, c.section = True, None
    assert [name for name, _, _ in find_layers([a, b, c])] == ["a and b"]
    c.section = "s"
    layers = find_layers(sets)
    assert choose_layer(layers, a, b, recent=b) == (a, b)  # it is also in the next layer
    assert choose_layer(layers, a, b, recent=c) == (c, d)
    # Tops of formations do not have a lower boundary, and names in pairs come first.
    for item, name in zip(sets, ("top A", "top B", "top C", "top D")):
        item.name = name
    assert len(find_layers(sets)) == 3
    for item, name in zip(sets, ("A, upper", "A, lower", "B, upper", "B, lower")):
        item.name = name
    assert [name for name, _, _ in find_layers(sets)] == ["A", "B"]


def test_open_and_save_a_section(window, tmp_path):
    dialog = OpenDialog(file("horizons.csv"))
    assert (dialog.kind.currentData(), dialog.written.currentIndex()) == ("boundary", 1)
    assert not dialog.together.isVisibleTo(dialog)
    dialog.accept()
    names = [f"Horizon {i}" for i in range(1, 6)]
    assert [(item.name, len(item)) for item in dialog.result_sets] == [(n, 25) for n in names]
    window.add_opened(dialog.result_sets)
    panel, sets = window.folds_panel, window.sets
    assert len({item.color for item in sets}) == 5 and window.selected is sets[0]
    assert panel.layer.currentText() == "All the layers" and len(panel.options.layers) == 4
    assert panel.layer.count() == 5 and "t'α" in window.results.toPlainText()
    for i in range(4):
        panel.layer.setCurrentIndex(i + 1)
        assert not panel.options.layers
        assert (panel.options.upper, panel.options.lower) == (sets[i], sets[i + 1])
        assert "t'α" in window.results.toPlainText()
    # The section is still one after the project is saved, and another one is different.
    project = tmp_path / "a.pyfabric"
    window.save_project(project)
    assert len(find_layers(project_file.read_project(project)[1])) == 4
    dialog = OpenDialog(file("horizons.csv"))
    dialog.accept()
    window.add_opened(dialog.result_sets)
    assert {item.section for item in window.sets} == {"horizons", "horizons 2"}
    assert panel.layer.count() == 10  # eight layers and the two sections
    assert panel.layer.currentText() == "All the layers of horizons 2"

    sets[1].visible = False
    path = tmp_path / "saved.csv"
    items = [sets[2], sets[0], sets[5]]
    sets[0].set_value(0, 0, "-200")
    window.save_section(path, items)
    again = read_section([path])
    assert [item.name for item in again] == ["Horizon 3", "Horizon 1", "Horizon 1 (2)"]
    np.testing.assert_allclose(again[1].values, sets[0].values)
    assert not sets[0].changed and not window.questions and not window.errors
    window.list.setCurrentRow(0)
    window.answer = False
    window.save_data(path)  # the other two would be lost
    assert "Horizon 3, Horizon 1" in window.questions[0] and len(read_section([path])) == 3
    window.save_section(path, items)
    assert "the data came from" in window.questions[1]


def test_all_the_layers_of_a_section_together():
    sets = read_section([file("horizons.csv")])
    layers = find_sections(find_layers(sets))["horizons"]
    options, figure = FoldOptions("isogons", layers=layers), Figure(layout="constrained")
    every, report = draw_folds(figure, sets, options)
    assert "4 of 4 layers with isogons" in report
    for (name, upper, lower), one in zip(layers, every):  # the same as one at a time
        alone = dip_isogons(upper.values, lower.values, tolerance=None)
        np.testing.assert_array_equal(one.ratios, alone.ratios)
        assert name in report
    dip, *row = next(line for line in report.splitlines() if line.startswith("-60")).split("\t")
    assert [float(value) for value in row] == [round(one.ratios[0], 3) for one in every]
    numbers = [text.get_text() for text in figure.axes[0].texts if "°" not in text.get_text()]
    assert numbers == ["1", "2", "3", "4"]
    assert sum("0°" == text.get_text() for text in figure.axes[0].texts) == 1

    options.diagram = "thickness"
    draw_folds(figure, sets, options)
    assert [ax.get_title() for ax in figure.axes] == ["Left limb", "Right limb"]
    for ax, side in zip(figure.axes, ("left", "right")):
        assert len(ax.lines) == 2 + 4
        for line, one in zip(ax.lines[2:], every):
            dips, ratios = one.limb(side)
            order = np.argsort(dips)
            np.testing.assert_allclose(line.get_xydata().T, (dips[order], ratios[order]))


def test_a_layer_without_isogons_does_not_hide_the_others():
    sets = read_section([file("horizons.csv")])
    sets[4] = DataSet("flat", "boundary", [[0, 0], [1, -1], [2, -2]])
    sets[4].section = "horizons"
    options = FoldOptions("isogons", layers=tuple(find_layers(sets)))
    figure = Figure(layout="constrained")
    every, report = draw_folds(figure, sets, options)
    assert every[3] is None and None not in every[:3]
    assert "3 of 4 layers" in report and "must have one hinge" in report
    grey = [line for line in figure.axes[0].lines if line.get_color() == "0.55"]
    np.testing.assert_array_equal(grey[0].get_xydata(), sets[4].values)
    assert len(grey) == 1


def test_leaning_layers_keep_their_place_in_the_section():
    sets = read_section([file("horizons.csv")])
    a = np.radians(20)
    turn = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    leaning = [DataSet(item.name, "boundary", item.values @ turn) for item in sets]
    for item in leaning:
        item.section, item.tilt = "s", 20
    drawn = []
    for some in (sets, leaning):
        figure = Figure(layout="constrained")
        every, _ = draw_folds(figure, some, FoldOptions("isogons", layers=tuple(find_layers(some))))
        drawn.append((every, [line.get_xydata() for line in figure.axes[0].lines]))
    for one, other in zip(*(every for every, _ in drawn)):
        np.testing.assert_allclose(one.ratios, other.ratios, atol=1e-6)
    for one, other in zip(*(lines for _, lines in drawn)):
        np.testing.assert_allclose(one @ turn, other, atol=1e-6)


def test_choose_all_the_layers_in_the_window(window, tmp_path):
    window.add_opened(read_section([file("horizons.csv")]))
    panel, sets = window.folds_panel, window.sets
    window.list.setCurrentRow(3)  # to see its table
    assert len(panel.options.layers) == 4 and not panel.controls["upper"].isEnabled()
    panel.controls["tilt"].setValue(5)
    panel.controls["tolerance"].setValue(1)
    assert [(item.tilt, item.tolerance) for item in sets] == [(5, 1)] * 4 + [(0, 0)]
    panel.controls["tilt"].setValue(0)

    def check(row, on):
        window.list.item(row).setCheckState(
            QtCore.Qt.CheckState.Checked if on else QtCore.Qt.CheckState.Unchecked)

    check(0, False)
    assert len(panel.options.layers) == 3
    check(3, False)  # only the layer between the second and the third is left
    assert not panel.options.layers and panel.options.upper is sets[1]
    check(3, True)
    check(0, True)
    assert len(panel.options.layers) == 4

    project = tmp_path / "a.pyfabric"
    window.save_project(project)
    panel.layer.setCurrentIndex(2)
    assert panel.options.upper is sets[1] and panel.controls["upper"].isEnabled()
    window.list.setCurrentRow(4)  # another layer, still one at a time
    assert panel.options.upper is sets[3] and not panel.options.layers
    window.answer = True
    window.open_project(project)
    assert len(panel.options.layers) == 4 and not window.errors
    # A layer of other files is shown alone, and the section comes back with its data.
    for side in ("upper", "lower"):
        window.add_set(read_data(file(f"fold_{side}.csv"), "boundary"))
    assert not panel.options.layers and panel.options.upper is window.sets[5]
    window.list.setCurrentRow(1)
    assert len(panel.options.layers) == 4


def test_zoom_stays_with_all_the_layers(window):
    window.add_opened(read_section([file("horizons.csv")]))
    ax = window.folds.figure.axes[0]
    ax.set_xlim(-50, 50)
    ax.set_ylim(0, 80)
    window.folds_panel.controls["step"].setValue(5)
    window.folds_panel.controls["tilt"].setValue(3)
    np.testing.assert_allclose(window.folds.figure.axes[0].get_xlim(), (-50, 50))
    np.testing.assert_allclose(window.folds.figure.axes[0].get_ylim(), (0, 80))


def test_open_several_boundaries_at_once(window, tmp_path, monkeypatch):
    paths = []
    for i in (10, 2, 1):
        paths.append(tmp_path / f"h{i}.dat")
        points = read_data(file("fold_upper.csv"), "boundary").values - [0, 40 * i]
        np.savetxt(paths[-1], points, fmt="%.1f", delimiter="\t",
                   header="x\tz", comments="")
    opened = []

    def run(dialog):
        opened.append((dialog.path.name, dialog.together.isVisibleTo(dialog)))
        dialog.together.setChecked(together)
        if accepted:
            dialog.accept()
            assert not dialog.message.text()
        return accepted

    monkeypatch.setattr(OpenDialog, "exec", run)
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileNames",
                        lambda *_: (list(map(str, paths)), ""))
    together = accepted = True
    window.choose_files()
    assert opened == [("h1.dat", True)] and not window.errors
    assert [item.name for item in window.sets] == ["h1", "h2", "h10"]  # 2 before 10
    assert window.folds_panel.layer.count() == 3
    window.close_all()
    together = False
    window.choose_files()
    assert [name for name, _ in opened[1:]] == ["h1.dat", "h2.dat", "h10.dat"]
    assert [item.section for item in window.sets] == [None] * 3
    window.close_all()
    opened.clear()
    together, accepted = True, False
    window.choose_files()  # one Cancel is enough
    assert len(opened) == 1 and not window.sets
    paths[0].write_text("a,b\n1,2\n")
    dialog = OpenDialog(paths[2], others=paths[:2])
    dialog.accept()
    assert "h10.dat" in dialog.message.text() and not dialog.result_sets


def test_save_checked_boundaries(window, tmp_path, monkeypatch):
    assert not window.section_action.isEnabled()
    window.add_opened(read_section([file("horizons.csv")]))
    assert window.section_action.isEnabled()
    window.sets[4].visible = False
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *args: (
        asked.append(args[2]), (str(tmp_path / "a"), args[3].split(";;")[1]))[1])
    asked = []
    window.choose_section_file()
    assert Path(asked[0]).name == "horizons.csv" and not window.errors
    assert ";" in (tmp_path / "a.csv").read_text(encoding="utf-8-sig")
    assert len(read_section([tmp_path / "a.csv"])) == 4
    for item in window.sets:
        item.visible = False
    window.choose_section_file()
    assert len(asked) == 1


@pytest.mark.parametrize("kind, good, bad", [
    ("folds", "33 75 67 130 100 150", "67 130 33 75 100 150"), ("boundary", "10,5 -20", "10"),
    ("thicknesses", "30 0.9", "95 1"), ("thicknesses", "0 2", "10 0")])
def test_typed_values_of_folds(kind, good, bad, tmp_path):
    item = DataSet("a", kind)
    item.add(good)
    with pytest.raises(ValueError):
        item.add(bad)
    assert len(item) == 1
    item.save(tmp_path / "a.csv", ",")
    np.testing.assert_allclose(read_data(tmp_path / "a.csv", kind).values, item.values)


def picture_of(x, y, turn=0, size=(400, 300)):
    """Pixels of a point given with x to the right and y up, in a picture that is not level."""
    a = np.radians(turn)
    return (size[0] + x * np.cos(a) - y * np.sin(a), size[1] - x * np.sin(a) - y * np.cos(a))


@pytest.mark.parametrize("vergence", [0, 25, -25])
@pytest.mark.parametrize("side, up", [(1, 1), (-1, 1), (1, -1)])
def test_quarter_fold_of_a_picture(vergence, side, up):
    slope = np.tan(np.radians(vergence))
    upright = np.array([(0, 0), (90, 100), (30, 50), (60, 87)]) * (side, up)
    points = [(x + y * slope, y) for x, y in upright]
    level = [picture_of(200, 0, 12), picture_of(0, 0, 12)]  # also in the other order
    clicks = [picture_of(x, y, 12) for x, y in points]
    assert level_angle(level) == pytest.approx(12)
    axial = [picture_of(0, 0, 12), picture_of(100 * slope, 100, 12)]
    for line in (axial, axial[::-1]):
        assert axial_angle(line, level) == pytest.approx(vergence, abs=1e-9)
    expected = fold_shape(upright[[2, 3, 1]])
    for order in ([0, 1, 2, 3], [0, 1, 3, 2]):
        row = quarter_fold([clicks[i] for i in order], level, vergence)
        found = DataSet("a", "folds", [row]).data[0]
        assert (found.b1, found.b3) == pytest.approx((expected.b1, expected.b3), abs=0.001)
    # The other two points are on the guides.
    for guide, click in zip(fold_guides(*clicks[:2], level, vergence), clicks[2:]):
        along, away = guide[1] - guide[0], np.array(click) - guide[0]
        assert along[0] * away[1] - along[1] * away[0] == pytest.approx(0, abs=1e-6)
    with pytest.raises(ValueError):
        axial_angle(level, level)


@pytest.mark.parametrize("name, kind, n", [
    ("quarter_folds.csv", "folds", 4), ("fold_upper.csv", "boundary", 21)])
def test_open_folds(app, name, kind, n):
    dialog = OpenDialog(file(name))
    dialog.accept()
    assert (dialog.result_sets[0].kind, len(dialog.result_sets[0])) == (kind, n)


def test_open_thicknesses(app, tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("Mergulho;Espessura\n0;2,5\n30;2,1\n")
    dialog = OpenDialog(path)
    dialog.accept()
    assert dialog.result_sets[0].kind == "thicknesses"
    np.testing.assert_array_equal(dialog.result_sets[0].values, [[0, 2.5], [30, 2.1]])
    path.write_text("dip,thickness\n0,2.5\n95,1\n10,0\n")
    with pytest.raises(ValueError, match="(?s)row 3: dip must.*row 4: thickness must"):
        read_thicknesses(path)


def test_folds_tab(window):
    window.add_set(read_data(file("quarter_folds.csv"), "folds"))
    panel = window.folds_panel
    assert window.tabs.currentWidget() is window.folds and panel.options.diagram == "fourier"
    assert "quarter folds, n = 4" in window.results.toPlainText()
    for side in ("upper", "lower"):
        window.add_set(read_data(file(f"fold_{side}.csv"), "boundary"))
    assert panel.options.diagram == "isogons"
    assert panel.controls["upper"].currentText() == "fold_upper"
    assert "t'α" in window.results.toPlainText()
    choose(panel.controls["diagram"], "thickness")
    assert window.folds.figure.axes
    window.close_set()
    assert panel.options.lower is None and "need two" in window.results.toPlainText()
    for tab in (window.stereonet, window.rose, window.fabric):  # they do not use folds
        window.tabs.setCurrentWidget(tab)


def picture_click(tool, x, y, button=1, double=False):
    """Click on a pixel of the picture, wherever it is on the screen."""
    tool.canvas.draw()
    place = tool.ax.transData.transform(tool.view.transform((x, y)))
    tool.canvas.callbacks.process("button_press_event", MouseEvent(
        "button_press_event", tool.canvas, *place, button=button, dblclick=double))


def fold_pixel(x, y):
    """Pixel of data/fold.png, from the position on the fold."""
    return picture_of(x, y, FOLD["turn"], FOLD["centre"])


def curve(x, down=0):
    return fold_pixel(x, FOLD["height"] * np.cos(np.pi * x / (2 * FOLD["width"])) - down)


def test_click_a_quarter_fold_on_a_picture(window):
    tool, width = window.picture, FOLD["width"]
    window.folds_panel.picture_wanted.emit()
    assert tool.isVisible() and not tool.add.isEnabled() and tool.help.text() == "Open a picture"
    tool.open_picture(file("fold.png"))
    tool.targets["level"].setChecked(True)
    for x in (-width, width):
        picture_click(tool, *curve(x))
    assert tool.target == "fold" and "Picture turned 10.0°" in tool.message.text()
    clicks = [curve(x) for x in (-width, 0, -width * 2 / 3, -width / 3)]
    picture_click(tool, *clicks[0])
    picture_click(tool, 100, 100)
    picture_click(tool, 0, 0, button=3)  # takes the last one back
    for x, y in clicks[1:]:
        assert not tool.add.isEnabled()
        number = len(tool.points["fold"]) + 1
        assert f"{number} of 4" in tool.help.text()
        dashed = [line for line in tool.ax.lines if line.get_linestyle() == "--"]
        assert len(dashed) == (2 if number > 2 else 0)
        picture_click(tool, x, y)
    picture_click(tool, 50, 50)  # nothing: the fold is complete
    assert len(tool.points["fold"]) == 4
    tool.add.click()
    item = window.selected
    assert (item.name, item.kind, len(item)) == ("fold", "folds", 1) and item.changed
    shape = item.data[0]
    # A sine curve: b1 = height x pi / (2 width).
    assert shape.b1 == pytest.approx(FOLD["height"] * np.pi / (2 * width), abs=0.01)
    assert shape.b3 == pytest.approx(0, abs=0.01)
    for x in (width, 0, width * 2 / 3, width / 3):
        picture_click(tool, *curve(x))
    tool.add.click()
    assert len(window.sets) == 1 and len(item) == 2 and item.data[1].b1 == pytest.approx(
        shape.b1, abs=0.01)
    window.undo_action.trigger()
    assert len(item) == 1


def test_click_a_layer_on_a_picture(window):
    tool, width = window.picture, FOLD["width"]
    tool.open_beside()
    tool.open_picture(file("fold.png"))
    choose(tool.mode, "layer")
    assert not tool.targets["fold"].isVisible() and tool.target == "upper"
    tool.targets["axial"].setChecked(True)  # the picture is not level
    for y in (0, 100):
        picture_click(tool, *fold_pixel(0, y))
    assert "Axial plane -10.0°" in tool.message.text() and tool.target == "upper"
    for side, down in (("upper", 0), ("lower", FOLD["thickness"])):
        tool.targets[side].setChecked(True)
        for x in np.linspace(-width, width, 13):
            picture_click(tool, *curve(x, down))
    tool.add.click()
    options = window.folds_panel.options
    assert [options.upper.name, options.lower.name] == ["fold 1, upper", "fold 1, lower"]
    assert options.tolerance == 2 and "Smoothed" in window.results.toPlainText()
    assert not tool.points["upper"] and tool.target == "upper"  # ready for another layer
    assert options.tilt == -10 and options.diagram == "isogons"
    isogons = draw_folds(Figure(), window.sets, options)[0]
    # A similar fold: the relative thickness is the cosine of the dip.
    assert isogons.dips.min() <= -40 and isogons.dips.max() >= 40
    np.testing.assert_allclose(isogons.ratios, np.cos(np.radians(isogons.dips)), atol=0.02)


def test_pictures_that_cannot_be_used(window, tmp_path):
    tool = window.picture
    path = tmp_path / "bad.png"
    path.write_text("not a picture")
    tool.open_picture(path)
    assert "bad.png" in tool.message.text() and tool.ax is None
    tool.open_picture(file("fold.png"))
    for point in ((100, 100), (100, 50), (200, 50), (300, 50)):  # the hinge is above
        picture_click(tool, *point)
    assert "in order" in tool.message.text() and not tool.add.isEnabled()
    tool.clear_button.click()
    assert not tool.points["fold"]
    tool.toolbar.zoom()
    picture_click(tool, 100, 100)
    assert not tool.points["fold"]


def test_check_marks_in_the_folds_tab(window):
    def check(row, on):
        state = QtCore.Qt.CheckState
        window.list.item(row).setCheckState(state.Checked if on else state.Unchecked)

    def shown():
        """Labels or, for the isogons, the number of lines."""
        axes = window.folds.figure.axes
        return axes[0].get_legend_handles_labels()[1] or len(axes[0].lines) if axes else None

    options = window.folds_panel.options
    window.add_set(read_data(file("quarter_folds.csv"), "folds"))
    window.add_set(read_data(file("fold_upper.csv"), "boundary"))
    assert shown() == ["fold_upper"]  # one boundary is drawn, and the message asks for the other
    assert "need two boundaries: open" in window.results.toPlainText()
    check(1, False)
    assert options.diagram == "fourier" and shown() == ["quarter_folds"]
    check(1, True)
    window.add_set(read_data(file("fold_lower.csv"), "boundary"))
    assert options.diagram == "isogons" and shown() > 2
    check(1, False)
    assert shown() == ["fold_lower"] and "check the upper" in window.results.toPlainText()
    check(2, False)
    assert options.diagram == "fourier" and shown() == ["quarter_folds"]
    check(0, False)
    assert shown() is None and "Check the data" in window.folds.figure.texts[0].get_text()
    check(1, True)
    check(2, True)
    assert options.diagram == "isogons" and shown() > 2
    assert (options.upper.name, options.lower.name) == ("fold_upper", "fold_lower")
    choose(window.folds_panel.controls["diagram"], "thickness")
    assert shown() == ["Left limb", "Right limb"]
    check(1, False)
    assert shown() is None and "need two" in window.folds.figure.texts[0].get_text()
    # The quarter folds are still checked, but the plot is that of the last data checked.
    check(1, True)
    check(0, True)
    assert options.diagram == "fourier" and shown() == ["quarter_folds"]
    for row in (1, 2):
        check(row, False)
    assert options.diagram == "fourier"
    check(1, True)
    assert options.diagram == "thickness"  # chosen before for this boundary
    choose(window.folds_panel.controls["diagram"], "isogons")
    assert shown() == ["fold_upper"]
    window.sets[2].diagram = None
    check(2, True)
    assert options.diagram == "isogons" and shown() > 2
    check(2, False)
    check(1, False)
    check(2, True)
    assert shown() == ["fold_lower"]


def test_undo_clear_and_open_again(window):
    tool, width = window.picture, FOLD["width"]
    tool.open_beside()
    tool.undo_button.click()  # nothing to undo
    tool.open_picture(file("fold.png"))

    def click_all():
        tool.targets["level"].setChecked(True)
        for x in (-width, width, -width, 0, -width * 2 / 3, -width / 3):
            picture_click(tool, *curve(x))

    def is_clean():
        return (not any(tool.points.values()) and not tool.ax.lines and not tool.ax.texts
                and tool.turned == 0 and tool.target == "fold" and not tool.add.isEnabled())

    assert is_clean()
    click_all()
    for left in range(5, -1, -1):  # goes back from the fold to the horizontal line
        tool.undo_button.click()
        assert sum(map(len, tool.points.values())) == left
        assert tool.turned == pytest.approx(10 if left >= 2 else 0, abs=0.1)
    click_all()
    tool.targets["level"].setChecked(True)  # another horizontal line
    for x in (-width, width):
        picture_click(tool, *curve(x))
    assert len(tool.points["level"]) == 2 and len(tool.points["fold"]) == 4
    tool.clear_button.click()
    assert is_clean()
    click_all()
    tool.add.click()
    assert tool.ax.lines and tool.points["level"]  # ready for another fold
    tool.open_beside()  # it is already open: nothing changes
    assert tool.points["level"]
    tool.close_button.click()
    window.folds_panel.picture_wanted.emit()
    assert tool.isVisible() and tool.ax is not None and is_clean()
    assert len(window.selected) == 1  # the data are kept


def test_several_layers(window):
    panel, options = window.folds_panel, window.folds_panel.options
    points = np.array([[-20, 0], [-10, 8], [0, 11], [10, 8], [20, 0]], dtype=float)

    def check(row, on):
        state = QtCore.Qt.CheckState
        window.list.item(row).setCheckState(state.Checked if on else state.Unchecked)

    def shown():
        return [None if item is None else item.name for item in (options.upper, options.lower)]

    for tilt in (0.0, 5.0, -5.0):
        window.add_layer("photo", points, points - (0, 5), tilt)
    layers = [panel.layer.itemText(i) for i in range(panel.layer.count())]
    assert layers == ["photo 1", "photo 2", "photo 3"] and options.tilt == -5
    panel.layer.setCurrentIndex(0)
    assert shown() == ["photo 1, upper", "photo 1, lower"] and options.tilt == 0
    assert "photo 1, upper and photo 1, lower" in window.results.toPlainText()
    window.list.setCurrentRow(3)  # a data set of another layer selected in the list
    assert shown() == ["photo 2, upper", "photo 2, lower"] and options.tilt == 5
    panel.controls["tolerance"].setValue(0)
    panel.layer.setCurrentIndex(2)
    assert options.tolerance == 2
    panel.layer.setCurrentIndex(1)
    assert options.tolerance == 0  # each layer keeps its own
    for row in range(6):
        check(row, False)
    for rows in ((0, 2), (1, 3), (0, 3)):  # two uppers, two lowers and two layers
        for row in rows:
            check(row, True)
        assert shown() == [None, None] and "same layer" in window.results.toPlainText()
        for row in rows:
            check(row, False)
    for row in (4, 5, 0, 3):
        check(row, True)
    assert shown() == ["photo 3, upper", "photo 3, lower"]
    # Another pair is possible, if it is chosen in the panel.
    choose(panel.controls["lower"], window.sets[3])
    assert shown() == ["photo 3, upper", "photo 2, lower"]
    assert panel.layer.currentText() == "(chosen below)"
    window.redraw()
    assert shown() == ["photo 3, upper", "photo 2, lower"]
    panel.layer.setCurrentIndex(panel.layer.findText("photo 3"))
    assert shown() == ["photo 3, upper", "photo 3, lower"]


# Strain

STRAIN_FILES = [
    ("ellipses.csv", "ellipses", 80), ("centres.csv", "centres", 121),
    ("outlines.csv", "outlines", 60), ("markers.csv", "line pairs", 12),
    ("ellipsoids.csv", "ellipsoids", 15), ("veins.csv", "veins", 120)]


def strain_set(kind):
    name = next(name for name, one, _ in STRAIN_FILES if one == kind)
    columns = {"columns": {"x": "x", "y": "y", "radius": "radius"}} if kind == "centres" else {}
    return read_data(file(name), kind, **columns)


@pytest.mark.parametrize("name, kind, n", STRAIN_FILES)
def test_open_save_and_read_strain_again(app, tmp_path, name, kind, n):
    dialog = OpenDialog(file(name))
    dialog.accept()
    item = dialog.result_sets[0]
    assert (item.kind, item.count) == (kind, n) and not dialog.notes
    path = tmp_path / "again.csv"
    item.save(path, ",")
    dialog = OpenDialog(path)
    dialog.accept()
    assert dialog.result_sets[0].kind == kind
    np.testing.assert_allclose(dialog.result_sets[0].values, item.values)


def test_centres_without_radii(app, tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("x,y\n1,2\n3,4\n5,9\n")
    dialog = OpenDialog(path)
    assert dialog.kind.currentData() == "boundary"  # the same names: the user chooses
    choose(dialog.kind, "centres")
    dialog.accept()
    assert dialog.result_sets[0].kind == "centres" and dialog.result_sets[0].values.shape == (3, 2)
    assert not has_radii(dialog.result_sets[0])


@pytest.mark.parametrize("kind, good, bad", [
    ("ellipses", "2,5 30", "0.5 30"), ("centres", "10 20 5", "10 20"),
    ("centres", "10 20", "10 20 5"), ("outlines", "1 10 20", "10 20"),
    ("line pairs", "30 -45", "30"), ("ellipsoids", "140 120 80", "80 120 140"),
    ("veins", "120/30 extension", "120/30"), ("veins", "S30W/25 s", "120/30 other")])
def test_typed_values_of_strain(kind, good, bad):
    item = DataSet("a", kind)
    item.add(good)
    with pytest.raises(ValueError, match="ratio must|write it as|in order|strain must"):
        item.add(bad)
    assert len(item) == 1
    item.undo()
    assert len(item) == 0


def test_strain_diagrams_are_those_of_the_library():
    figure, options = Figure(), StrainOptions()
    item = strain_set("ellipses")
    result, handles, text = draw_strain(figure, [item], item, options)
    expected = rf_phi(*read_ellipses(file("ellipses.csv")))
    assert handles is None and str(expected) in text
    options.level = 10
    assert draw_strain(figure, [item], item, options)[0].level == 10
    item, options.diagram = strain_set("outlines"), "projection"
    outlines = read_outlines(file("outlines.csv"))
    result, _, text = draw_strain(figure, [item], item, options)
    assert str(result) == str(projection_strain(outlines)) and str(result) in text
    options.diagram, options.normalised = "fry", True
    plot, handles, _ = draw_strain(figure, [item], item, options)
    np.testing.assert_allclose(
        plot.offsets, FryDiagram(*outline_centres(outlines), ax=Figure().add_subplot()).offsets)
    assert handles.ellipse.ratio == 1 and not handles.ellipse.adjusted
    item, options.diagram = strain_set("line pairs"), "wellman"
    plot, handles, text = draw_strain(figure, [item], item, options)
    pairs = read_markers(file("markers.csv"))
    np.testing.assert_allclose(
        plot.points, WellmanDiagram(*pairs, ax=Figure().add_subplot()).points)
    assert "not a result" in text


def test_strain_of_the_matrices_in_the_window(app):
    figure, options = Figure(), StrainOptions(strain_from="matrices")
    item, objects = strain_set("ellipses"), read_ellipses(file("ellipses.csv"))
    text = draw_strain(figure, [item], item, options)[2]
    assert str(matrix_strain(*objects)) in text
    assert "Symmetry 0.95" in text and "χ²" not in text and "95% margins" not in text
    options.margins = True
    text = draw_strain(figure, [item], item, options)[2]
    assert str(matrix_strain(*objects, margins=True)) in text
    panel = StrainPanel()
    assert panel.options.strain_from == "chi2" and not panel.controls["margins"].isEnabled()
    box = panel.controls["strain_from"]
    box.setCurrentIndex(box.findData("matrices"))
    assert panel.controls["margins"].isEnabled()
    panel.controls["margins"].setChecked(True)
    other = StrainPanel()
    other.restore(panel.state())
    assert other.options.strain_from == "matrices" and other.options.margins
    old = {k: v for k, v in panel.state().items() if k not in ("strain_from", "margins")}
    other.restore(old)  # a project of an earlier version
    assert other.options.strain_from == "chi2" and not other.options.margins


def test_strain_without_a_result():
    figure = Figure()
    few = DataSet("few", "ellipses", [[2, 30]])
    assert "at least 5 objects" in draw_strain(figure, [few], few, StrainOptions())[2]
    points = DataSet("a", "centres", [[0, 0], [5, 1], [2, 9]])
    text = draw_strain(figure, [points], points, StrainOptions("fry", normalised=True))[2]
    assert "needs the radius" in text and not figure.axes
    for diagram in ("rf_phi", "fry", "projection", "wellman", "flinn", "hsu", "talbot"):
        assert "needs" in draw_strain(figure, [], None, StrainOptions(diagram))[2]
    points.visible = False
    assert "Check the data" in draw_strain(figure, [points], None, StrainOptions("fry"))[2]


def test_move_an_ellipse():
    circle = Ellipse(2.0, 2.0)
    a = np.radians(30)
    one = circle.moved("first", 2 * np.cos(a), 2 * np.sin(a))
    assert (one.ratio, one.direction, one.long_axis) == pytest.approx((2, 30, 4))
    # The short axis can become the long one, without a jump.
    other = one.moved("second", -3 * np.sin(a), 3 * np.cos(a))
    assert (other.ratio, other.direction, other.long_axis) == pytest.approx((1.5, -60, 6))
    larger = one.moved("size", 4 * np.cos(a), 4 * np.sin(a))
    assert (larger.ratio, larger.direction, larger.long_axis) == pytest.approx((2, 30, 8))
    for handle in ("first", "second", "size"):
        moved = one.moved(handle, 0, 0)
        assert np.isfinite(moved.ratio) and moved.ratio <= 200
    np.testing.assert_allclose(Ellipse.of(2, 30, 4).ends(), one.ends())


def strain_mouse(window, name, x, y, button=None):
    canvas = window.strain.canvas
    canvas.draw()
    place = window.handles.ax.transData.transform((x, y))
    canvas.callbacks.process(name, MouseEvent(name, canvas, *place, button=button))


def drag(window, start, end):
    strain_mouse(window, "button_press_event", *start, 1)
    for part in (0.5, 1):
        strain_mouse(window, "motion_notify_event",
                     *(np.array(start) * (1 - part) + np.array(end) * part))
    strain_mouse(window, "button_release_event", *end, 1)


def test_drag_the_ellipse_of_the_window(window, tmp_path):
    item = strain_set("line pairs")
    window.add_set(item)
    panel, a = window.strain_panel, np.radians(30)
    assert window.tabs.currentWidget() is window.strain
    assert panel.options.diagram == "wellman" and not panel.again.isEnabled()
    long = 2 * np.hypot(np.cos(a), 2 * np.sin(a))  # through the two reference points
    drag(window, (1, 0), (long / 2 * np.cos(a), long / 2 * np.sin(a)))
    drag(window, window.handles.ellipse.ends()[2], (-long / 4 * np.sin(a), long / 4 * np.cos(a)))
    ellipse = window.handles.ellipse
    assert (ellipse.ratio, ellipse.direction) == pytest.approx((2, 30), abs=1e-6)
    assert panel.values["ratio"].value() == 2 and "R = 2.00" in window.results.toPlainText()
    # The strain of the file: the points are on this ellipse.
    points = WellmanDiagram(*item.values.T, ax=Figure().add_subplot()).points
    along, across = ellipse._own_axes(*points.T)
    distance = np.hypot(2 * along / ellipse.first, 2 * across / ellipse.second)
    np.testing.assert_allclose(distance, 1, atol=0.1)
    # Far from the ellipse and with the zoom on, nothing moves.
    drag(window, (0.1, 0.1), (0.5, 0.5))
    window.strain.toolbar.zoom()
    drag(window, ellipse.ends()[0], (1, 1))
    window.strain.toolbar.zoom()
    assert window.handles.ellipse == ellipse
    panel.values["ratio"].setValue(3)
    assert window.handles.ellipse.ratio == pytest.approx(3)
    assert window.handles.ellipse.long_axis == pytest.approx(long)
    # It is kept with its data, and not saved with the squares.
    window.add_set(strain_set("ellipses"))
    assert window.handles is None
    assert panel.options.diagram == "rf_phi" and not panel.values["ratio"].isEnabled()
    window.list.setCurrentRow(0)
    assert window.handles.ellipse.ratio == pytest.approx(3)
    window.save_figure(tmp_path / "a.png")
    assert (tmp_path / "a.png").exists() and window.handles.squares.get_visible()
    panel.again.click()
    assert window.handles.ellipse.ratio == 1 and not panel.again.isEnabled()
    panel.controls["ellipse"].setChecked(False)
    assert window.handles is None


def test_check_marks_in_the_strain_tab(window):
    panel, checked = window.strain_panel, QtCore.Qt.CheckState
    for kind in ("ellipses", "centres", "outlines"):
        window.add_set(strain_set(kind))
    window.add_set(DataSet("second", "ellipses", strain_set("ellipses").values[:20]))
    ellipses, centres, outlines, second = window.sets
    assert panel.set is second
    window.list.item(3).setCheckState(checked.Unchecked)
    assert panel.set is ellipses
    window.list.item(0).setCheckState(checked.Unchecked)
    assert panel.options.diagram == "projection" and panel.set is outlines
    window.list.item(2).setCheckState(checked.Unchecked)
    assert panel.set is centres
    window.list.item(0).setCheckState(checked.Checked)
    assert panel.options.diagram == "rf_phi" and panel.set is ellipses
    choose(panel.controls["diagram"], "projection")
    assert panel.set is None and "Check the data" in window.results.toPlainText()
    for row in (0, 1):
        window.list.item(row).setCheckState(checked.Unchecked)
    assert "Check the data" in window.results.toPlainText()
    for tab in (window.stereonet, window.rose, window.fabric, window.folds, window.faults):
        window.tabs.setCurrentWidget(tab)


def test_each_data_set_goes_back_to_its_diagram(window):
    panel = window.strain_panel
    for kind in ("ellipses", "outlines", "centres"):
        window.add_set(strain_set(kind))
    for row, diagram in ((2, "fry"), (1, "projection"), (0, "rf_phi"), (2, "fry"),
                         (1, "projection")):
        window.list.setCurrentRow(row)
        assert (panel.options.diagram, panel.set) == (diagram, window.sets[row])
    choose(panel.controls["diagram"], "fry")  # chosen for the outlines: it is kept
    assert panel.set is window.sets[1]
    window.list.setCurrentRow(0)
    window.list.setCurrentRow(1)
    assert (panel.options.diagram, panel.set) == ("fry", window.sets[1])
    choose(panel.controls["diagram"], "projection")
    window.list.setCurrentRow(2)
    window.close_set()
    assert panel.options.diagram == "projection"

    folds = window.folds_panel
    window.add_set(read_data(file("fold_upper.csv"), "boundary"))
    window.add_set(DataSet("t", "thicknesses", [[0, 1], [30, 0.9]]))
    assert folds.options.diagram == "thickness"
    window.list.setCurrentRow(2)
    assert folds.options.diagram == "isogons"
    choose(folds.controls["diagram"], "thickness")
    window.list.setCurrentRow(0)
    window.list.setCurrentRow(2)
    assert folds.options.diagram == "thickness"


def test_panels_fit_without_a_horizontal_scroll_bar(window):
    for i in range(window.panels.count()):
        window.tabs.setCurrentIndex(i)
        QtWidgets.QApplication.processEvents()
        assert window.panels.widget(i).horizontalScrollBar().maximum() == 0


# Position of the objects of data/objects.png and data/fossils.png


def pixels(centre, shape, places, size):
    x, y = (np.array(centre)[:, None] + shape @ np.array(places, dtype=float).T)
    return np.column_stack([size[0] / 2 + x, size[1] / 2 - y])


def axes_of(shape):
    """Ends of the two axes, as places of the circle that became the object."""
    _, _, turn = np.linalg.svd(shape)
    return [turn[0], -turn[0], turn[1], -turn[1]]


def corners(n):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([np.cos(t), np.sin(t)])


@pytest.fixture
def strain_tool(window):
    window.strain_panel.picture_wanted.emit()
    tool = window.strain_picture
    assert tool.isVisible() and tool.help.text() == "Open a picture"
    tool.open_picture(file("objects.png"))
    return tool


def test_click_ellipses_on_a_picture(window, strain_tool):
    tool, objects = strain_tool, strained_objects()[:12]
    expected = []
    for number, (centre, shape) in enumerate(objects, start=1):
        size = np.linalg.svd(shape)[1]
        expected.append(size[0] / size[1])
        for i, point in enumerate(pixels(centre, shape, axes_of(shape), OBJECTS["size"])):
            assert f"Object {number}, {i + 1} of 4" in tool.help.text()
            dashed = [line for line in tool.ax.lines if line.get_linestyle() == "--"]
            assert len(dashed) == (i >= 2)
            picture_click(tool, *point)
            picture_click(tool, *point, double=True)  # counts once
        if number == 10:
            tool.add.click()
    picture_click(tool, 5, 5)  # an object that is not complete waits
    tool.add.click()
    assert len(tool.points["ellipse"]) == 1 and not tool.add.isEnabled()
    item = window.selected
    assert (item.name, item.kind, len(window.sets), len(item)) == ("objects", "ellipses", 1, 12)
    np.testing.assert_allclose(item.values[:, 0], expected, rtol=1e-3)
    assert "12 objects" in window.results.toPlainText()
    window.undo_action.trigger()
    assert len(item) == 10


def test_click_outlines_and_centres_on_a_picture(window, strain_tool):
    tool, objects = strain_tool, strained_objects()[:12]
    choose(tool.mode, "outlines")
    clicked = []
    for number, (centre, shape) in enumerate(objects):
        points = pixels(centre, shape, corners(7), OBJECTS["size"])
        clicked.append(points * (1, -1) + (0, OBJECTS["size"][1]))
        for point in points:
            picture_click(tool, *point)
        assert tool.close_outline.isEnabled()
        if number % 2:
            tool.close_outline.click()
        else:
            picture_click(tool, *points[0] + 0.7)
        assert len(tool.objects) == number + 2
    tool.undo_button.click()  # opens the last one again
    assert len(tool.objects) == 12 and len(tool.objects[-1]) == 7
    tool.close_outline.click()
    tool.add.click()
    item = window.selected
    assert (item.kind, item.count) == ("outlines", 12)
    expected = projection_strain(clicked)
    assert str(expected) in window.results.toPlainText()
    # More outlines of the same picture go to the same data.
    for point in pixels(*objects[0], corners(6), OBJECTS["size"]):
        picture_click(tool, *point)
    tool.close_outline.click()
    tool.add.click()
    assert window.selected is item and item.count == 13

    choose(tool.mode, "circles")
    for centre, shape in objects[:4]:
        nearest = axes_of(shape)[2]
        for point in pixels(centre, shape, [(0, 0), nearest], OBJECTS["size"]):
            picture_click(tool, *point)
    tool.add.click()
    centres = window.selected
    assert centres.kind == "centres" and centres.values.shape == (4, 3)
    np.testing.assert_allclose(
        centres.values[:, 2], [np.linalg.svd(shape)[1][1] for _, shape in objects[:4]], atol=0.01)
    np.testing.assert_allclose(
        centres.values[:, :2],
        [np.array(centre) + np.array(OBJECTS["size"]) / 2 for centre, _ in objects[:4]], atol=0.01)
    tool.clear_button.click()
    choose(tool.mode, "centres")
    for x in (10, 20, 45):
        picture_click(tool, x, 10 + x)
    tool.add.click()
    assert window.selected is not centres and window.selected.values.shape == (3, 2)
    assert window.selected.name == "objects 2"


def test_click_fossils_on_a_picture_that_is_turned(window, strain_tool):
    tool, size = strain_tool, FOSSILS["size"]
    tool.open_picture(file("fossils.png"))
    choose(tool.mode, "pairs")
    # With a reference line at 10°, the ellipse is at 30° - 10° from it.
    tool.targets["level"].setChecked(True)
    for x in (100, 500):
        picture_click(tool, x, 400 - np.tan(np.radians(10)) * x)
    assert tool.target == "pair" and "turned 10.0°" in tool.message.text()
    for centre, shape in strained_fossils():
        for point in pixels(centre, shape, [(-1, 0), (1, 0), (0, 0), (0, 1)], size):
            picture_click(tool, *point)
    tool.add.click()
    item = window.selected
    assert item.kind == "line pairs" and len(item) == 12
    points = WellmanDiagram(*item.values.T, ax=Figure().add_subplot()).points
    a = np.radians(20)
    ellipse = Ellipse.of(2, 20, 2 * np.hypot(np.cos(a), 2 * np.sin(a)))
    along, across = ellipse._own_axes(*points.T)
    np.testing.assert_allclose(
        np.hypot(2 * along / ellipse.first, 2 * across / ellipse.second), 1, atol=1e-3)
    tool.close()
    tool.open_beside()  # without marks
    assert tool.ax is not None and not tool.points["pair"] and not tool.points["level"]


def test_undo_in_the_strain_picture(window, strain_tool):
    tool = strain_tool
    for x in (100, 140, 180, 220, 260):
        picture_click(tool, x, x)
    assert len(tool.objects) == 2
    tool.undo_button.click()
    tool.undo_button.click()  # also from a complete object
    assert len(tool.points["ellipse"]) == 3 and "4 of 4" in tool.help.text()
    tool.targets["level"].setChecked(True)
    picture_click(tool, 50, 50)
    picture_click(tool, 50, 50)
    assert "are the same" in tool.message.text() and not tool.add.isEnabled()
    tool.clear_button.click()
    assert not any(tool.points.values())
    choose(tool.mode, "pairs")
    for x, y in ((100, 100), (100, 100), (150, 100), (150, 100), (150, 160)):
        picture_click(tool, x, y)  # two lines with a common end; no line without length
    assert len(tool.objects) == 2
    tool.add.click()
    np.testing.assert_allclose(window.selected.values, [[0, 90]], atol=1e-6)


def pointer(tool, kind, x, y):
    """Move the mouse to a pixel of the picture, or click there, as the system does."""
    canvas, kinds, button = tool.canvas, QtCore.QEvent.Type, QtCore.Qt.MouseButton
    column, row = tool.ax.transData.transform(tool.view.transform((x, y)))
    ratio = canvas.device_pixel_ratio
    place = QtCore.QPointF(np.floor(column / ratio), np.floor(canvas.height() - row / ratio))
    held = button.LeftButton if kind == "click" else button.NoButton
    QtWidgets.QApplication.sendEvent(canvas, QtGui.QMouseEvent(
        kinds.MouseButtonPress if kind == "click" else kinds.MouseMove, place,
        QtCore.QPointF(canvas.mapToGlobal(place)), held, held,
        QtCore.Qt.KeyboardModifier.NoModifier))


def test_pointer_and_magnifier_on_a_picture(window, strain_tool):
    tool, shapes = strain_tool, QtCore.Qt.CursorShape
    choose(tool.mode, "centres")
    tool.canvas.draw()
    assert not tool.magnifier.isVisible()
    rng = np.random.default_rng(0)
    places = np.column_stack([rng.uniform(20, 780, 40), rng.uniform(20, 580, 40)])
    for place in places:
        pointer(tool, "move", *place)
        assert tool.magnifier.isVisible()
        assert tool.canvas.cursor().shape() == shapes.BitmapCursor
        # Never over the place to be clicked.
        column, row = tool.ax.transData.transform(place) / tool.canvas.device_pixel_ratio
        assert not tool.magnifier.geometry().contains(
            QtCore.QPoint(int(column), int(tool.canvas.height() - row)))
        pointer(tool, "click", *place)
        # What is clicked is in the middle of the magnifier.
        here = tool.magnifier._to_here(tool.ax.transData.transform(tool.points["centre"][-1]))
        np.testing.assert_allclose(here, tool.magnifier.SIZE / 2, atol=1e-6)
    errors = np.array(tool.points["centre"]) - places
    pixel = 800 / tool.ax.get_window_extent().width * tool.canvas.device_pixel_ratio
    assert np.abs(errors).max() <= 0.51 * pixel
    assert np.abs(errors.mean(axis=0)).max() < 0.2 * pixel  # not to one side

    tool.magnify.setChecked(False)
    pointer(tool, "move", 400, 300)
    assert not tool.magnifier.isVisible() and tool.canvas.aiming
    tool.magnify.setChecked(True)
    tool.toolbar.zoom()  # its own pointer
    pointer(tool, "move", 410, 300)
    assert not tool.magnifier.isVisible()
    assert tool.canvas.cursor().shape() == shapes.CrossCursor
    tool.toolbar.zoom()
    pointer(tool, "move", 400, 300)
    assert tool.magnifier.isVisible()
    assert tool.canvas.cursor().shape() == shapes.BitmapCursor


def test_magnifier_shows_the_picture(window, strain_tool):
    """The middle of the magnifier has the grey level of the picture there."""
    tool = strain_tool
    tool.canvas.draw()
    pixels = strained_picture(OBJECTS["size"], strained_objects())
    for turn in (False, True):
        if turn:
            tool.targets["level"].setChecked(True)
            for x in (100, 500):
                picture_click(tool, x, 400 - np.tan(np.radians(10)) * x)
            tool.canvas.draw()
        for centre, _ in strained_objects()[:8]:
            x, y = 400 + centre[0], 300 - centre[1]
            for place in ((x, y), (x + 25, y + 25)):
                column, row = np.round(place).astype(int)
                around = pixels[row - 2:row + 3, column - 2:column + 3]
                if around.min() != around.max():  # an edge
                    continue
                pointer(tool, "move", column, row)
                shown = tool.magnifier.grab().toImage()
                ratio = shown.devicePixelRatio()
                middle = int(tool.magnifier.SIZE / 2 * ratio)
                assert abs(shown.pixelColor(middle, middle).red() - around[2, 2]) <= 2


# Strain in three dimensions


def test_elongations_of_a_file_become_axes(app, tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("e1,e2,e3\n40,20,-20\n10,0,-5\n")
    dialog = OpenDialog(path)
    dialog.accept()
    assert dialog.result_sets[0].kind == "ellipsoids"
    np.testing.assert_allclose(dialog.result_sets[0].values, [[140, 120, 80], [110, 100, 95]])


def test_flinn_and_hsu_show_all_the_checked_sets(window):
    window.add_set(strain_set("ellipsoids"))
    window.add_set(DataSet("other", "ellipsoids", [[140, 120, 80], [100, 100, 100]]))
    panel, axes = window.strain_panel, read_ellipsoids(file("ellipsoids.csv"))
    assert panel.options.diagram == "flinn"

    def drawn(name):
        lines = window.strain.figure.axes[0].lines
        return next(line for line in lines if line.get_label() == name)

    points = drawn("ellipsoids"), drawn("other")
    np.testing.assert_allclose(points[0].get_ydata(), axes[:, 0] / axes[:, 1])
    np.testing.assert_allclose(points[1].get_xdata(), [1.5, 1])
    assert "1.17\t1.50" in window.results.toPlainText()
    panel.controls["logarithmic"].setChecked(True)
    np.testing.assert_allclose(
        drawn("ellipsoids").get_ydata(), np.log(axes[:, 0] / axes[:, 1]))
    choose(panel.controls["diagram"], "hsu")
    assert not window.strain.figure.axes[0].axison
    assert not panel.controls["logarithmic"].isVisibleTo(panel)
    window.list.item(1).setCheckState(QtCore.Qt.CheckState.Unchecked)
    assert "other" not in window.results.toPlainText()


def offered(panel):
    box = panel.controls["diagram"]
    return [box.itemData(i) for i in range(box.count()) if box.model().item(i).isEnabled()]


def test_only_the_diagrams_of_the_data_are_offered(window):
    panel = window.strain_panel
    assert offered(panel) == []
    for kind, diagrams in (("ellipses", ["rf_phi"]), ("outlines", ["fry", "projection"]),
                           ("centres", ["fry"]), ("ellipsoids", ["flinn", "hsu"]),
                           ("veins", ["talbot"])):
        window.add_set(strain_set(kind))
        assert offered(panel) == diagrams
    window.list.setCurrentRow(1)
    assert offered(panel) == ["fry", "projection"]
    folds = window.folds_panel
    for name, diagrams in (("quarter_folds", ["fourier"]),
                           ("fold_upper", ["isogons", "thickness"])):
        kind = "folds" if name == "quarter_folds" else "boundary"
        window.add_set(read_data(file(f"{name}.csv"), kind))
        assert offered(folds) == diagrams


def test_the_table_follows_the_check_marks(window):
    """Checking a data set again also selects it: the table and the diagram agree."""
    window.add_set(strain_set("ellipsoids"))
    window.add_set(strain_set("veins"))
    state, entry = QtCore.Qt.CheckState, window.list.item(0)
    entry.setCheckState(state.Unchecked)
    assert (window.selected.kind, window.strain_panel.options.diagram) == ("veins", "talbot")
    entry.setCheckState(state.Checked)
    assert (window.selected.kind, window.strain_panel.options.diagram) == ("ellipsoids", "flinn")
    assert window.table.rowCount() == 15
    entry.setCheckState(state.Unchecked)  # the diagram and the table go to the other one
    assert (window.selected.kind, window.strain_panel.options.diagram) == ("veins", "talbot")
    window.list.item(1).setCheckState(state.Unchecked)
    assert window.strain_panel.set is None and window.selected.kind == "veins"


def test_no_horizontal_scroll_bar_in_the_panels(window):
    window.show()
    window.add_set(strain_set("veins"))
    window.split.setSizes([300, 900, 1])
    for i in range(window.tabs.count()):
        window.tabs.setCurrentIndex(i)
        QtWidgets.QApplication.processEvents()
        assert window.panels.currentWidget().horizontalScrollBar().maximum() == 0


def cone_click(window, line, name="button_press_event"):
    net = window.handles.net
    x, y = project(line, net.projection, net.hemisphere)
    strain_mouse(window, name, float(x), float(y), 1)
    if name == "button_press_event":
        strain_mouse(window, "button_release_event", float(x), float(y), 1)


def cone_end(window, i, angle, aside=0):
    """Line at this angle from the axis of the cone, towards one of the other axes."""
    a, b, handles = np.radians(angle), np.radians(aside), window.handles
    return Line.from_vector(np.cos(a) * handles.centre + np.sin(a) * (
        np.cos(b) * handles.towards[i] + np.sin(b) * handles.towards[1 - i]))


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_place_the_cone_of_talbot(window, order):
    window.add_set(strain_set("veins"))
    panel, angles = window.strain_panel, (50, 30)
    assert panel.options.diagram == "talbot" and not panel.ellipsoid.isEnabled()
    assert "Click on the edge" in window.results.toPlainText()
    for i in order:  # the clicks are not exactly on the axes, but the angle is right
        cone_click(window, cone_end(window, i, angles[i], aside=8))
    veins, extended = read_veins(file("veins.csv"))
    expected = talbot(veins, extended, "extension", 50, 30)
    result = window.handles.result
    assert (result.xy, result.yz) == pytest.approx((expected.xy, expected.yz), abs=1e-6)
    assert str(expected) in window.results.toPlainText()
    assert "or fewer on the wrong side: X/Y" in window.results.toPlainText()
    assert [box.value() for box in panel.cone.values()] == [50, 30]
    # Another click does nothing; the squares can be dragged.
    cone_click(window, cone_end(window, 0, 75, aside=30))
    assert window.handles.angles == pytest.approx([50, 30])
    place = window.handles._places()[0][0]
    strain_mouse(window, "button_press_event", *place, 1)
    cone_click(window, cone_end(window, 0, 56), "motion_notify_event")
    strain_mouse(window, "button_release_event", *place, 1)
    assert window.handles.angles == pytest.approx([56, 30])
    panel.cone["short"].setValue(27)
    expected = talbot(veins, extended, "extension", 56, 27)
    assert window.handles.result.xy == pytest.approx(expected.xy, abs=1e-6)
    # Kept with the data, for each group inside the cone.
    choose(panel.controls["inside"], "shortening")
    assert window.handles.result is None
    choose(panel.controls["inside"], "extension")
    assert window.handles.result.xy == pytest.approx(expected.xy, abs=1e-6)
    panel.ellipsoid.click()
    item = window.selected
    assert (item.kind, panel.options.diagram) == ("ellipsoids", "flinn")
    assert item.values[0, 0] / item.values[0, 1] == pytest.approx(expected.xy, rel=1e-3)
    window.list.setCurrentRow(0)
    panel.cone_again.click()
    assert window.handles.angles == [None, None] and not panel.cone_again.isEnabled()


def test_cone_with_the_ends_on_the_same_diameter_or_too_wide(window):
    window.add_set(strain_set("veins"))
    for angle in (20, 45):  # far apart: a click near a square drags it
        cone_click(window, cone_end(window, 0, angle))
    assert window.handles.angles == [pytest.approx(45), None]
    assert "on the same diameter" in window.results.toPlainText()
    cone_click(window, cone_end(window, 1, 80))
    window.strain_panel.cone["short"].setValue(70)
    assert "too wide" in window.results.toPlainText()
    assert not window.strain_panel.ellipsoid.isEnabled()
    window.strain_panel.cone["long"].setValue(50)
    window.strain_panel.cone["short"].setValue(30)
    assert window.handles.result is not None


def test_y_is_the_axis_of_the_long_end():
    """The cone can be longer towards the axis with the smallest eigenvalue."""
    item, options = strain_set("veins"), StrainOptions("talbot")
    item.cones["extension"] = [30, 50]
    _, handles = draw_veins(Figure(), item, options)
    y, other = handles.result.axes[1], handles.result.axes[2]
    assert abs(y.vector @ handles.towards[1]) == pytest.approx(1)
    assert abs(other.vector @ handles.towards[0]) == pytest.approx(1)


def test_few_veins(window):
    window.add_set(DataSet("few", "veins", [[10, 20, 1], [30, 40, 0]]))
    assert "at least 3 veins" in window.results.toPlainText()
    window.add_set(DataSet("one group", "veins", [[10, 20, 0], [30, 40, 0], [90, 0, 0]]))
    assert "at least 3 veins with extension" in window.results.toPlainText()
    window.table.setData(window.table.index(0, 2), "extension")
    assert window.selected.values[0, 2] == 1 and window.selected.text(0, 2) == "extension"


def test_strain_along_a_line(window):
    tool = window.strain_mohr
    tool.open_beside()
    for field, text in zip(tool.fields, ("20", "-30", "-23")):
        field.setText(text)
    expected = strain_along_line(0.2, -0.3, -23)
    assert tool.message.text().lower() == str(expected).lower()
    choose(tool.input, "axes")
    for field, text in zip(tool.fields, ("12", "5", "0,5")):
        field.setText(text)
    expected = StrainMohrDiagram.from_axes(12, 5, ax=Figure().add_subplot()).angle(0.5)
    assert tool.message.text().lower() == str(expected).lower()
    tool.fields[1].setText("15")
    assert "in order" in tool.message.text() and not tool.figure.axes


@pytest.mark.parametrize("name, texts", [
    ("strain_mohr", ("20", "-30", "-23")), ("mohr", ("100", "20", "30"))])
def test_nothing_is_cut_in_the_mohr_diagrams(window, name, texts):
    tool = getattr(window, name)
    tool.open_beside()
    for field, text in zip(tool.fields, texts):
        field.setText(text)
    for size in ((560, 560), (638, 594), (900, 500), (560, 900)):
        tool.resize(*size)
        QtWidgets.QApplication.processEvents()
        tool.calculate()
        tool.canvas.draw()  # only once, as after typing
        ax, = tool.figure.axes
        whole, parts = tool.figure.bbox, [ax.yaxis.label, ax.xaxis.label, ax.get_legend()]
        for box in (part.get_window_extent() for part in parts):
            assert box.x0 >= 0 and box.y0 >= 0 and box.x1 <= whole.x1 and box.y1 <= whole.y1
        circle = ax.lines[0].get_window_extent()
        assert circle.width == pytest.approx(circle.height, rel=0.01)


@pytest.mark.parametrize("inside, angles", [
    ("extension", (50, 30)), ("extension", (49, 21.6)), ("shortening", (70, 60))])
def test_range_of_the_cones_that_separate_the_veins_as_well(inside, angles):
    item = strain_set("veins")
    item.cones[inside] = list(angles)
    _, handles = draw_veins(Figure(), item, StrainOptions("talbot", inside=inside))
    worst, found = len(handles.result.misplaced), [handles.result]
    for long in range(1, 90):
        for short in range(1, long + 1):
            try:
                found.append(talbot(*item.data, inside, long, short))
            except ValueError:
                pass
    kept = [(one.xy, one.yz) for one in found if len(one.misplaced) <= worst]
    (low, low2), (high, high2) = np.min(kept, axis=0), np.max(kept, axis=0)
    assert (f"Cones with {worst} or fewer on the wrong side: X/Y {low:.2f} to {high:.2f}, "
            f"Y/Z {low2:.2f} to {high2:.2f}") in handles.describe()


# Shear box


def test_shapes_of_the_shear_box():
    circle = shape("circle", (10, 10), (50, 90))
    np.testing.assert_allclose(np.hypot(*(circle - (30, 30)).T), 20)
    square = shape("square", (50, 50), (20, 10))
    assert square.min(axis=0).tolist() == [20, 20] and square.max(axis=0).tolist() == [50, 50]
    assert shape("line", (0, 0), (10, 5)).shape == (41, 2)


@pytest.mark.parametrize("step", [
    Step(45), Step(-30, percent=60), Step(-30, percent=60, shear_first=False)])
def test_circle_in_the_shear_box_is_the_strain_ellipse(step):
    box = ShearBox(objects=[shape("circle", (100, 100), (200, 200))])
    result = box.deformed(step)
    points = result.objects[0]
    centred = points[:-1] - points[:-1].mean(axis=0)
    long = np.hypot(*centred.T)
    ratio, angle = strain_ellipse(step.matrix)
    assert long.max() / long.min() == pytest.approx(ratio, rel=4e-3)
    x, y = centred[np.argmax(long)]
    assert abs((np.degrees(np.arctan2(y, x)) - angle + 90) % 180 - 90) < 2
    assert box.objects[0].max() == 200  # the original does not change
    assert result.height == pytest.approx(300 * step.percent / 100)


def test_strain_of_simple_shear():
    """With γ = 1: R = 2.62 and tan(2φ) = 2/γ."""
    ratio, angle = strain_ellipse(Step(45).matrix)
    assert ratio == pytest.approx((3 + np.sqrt(5)) / 2)
    assert np.tan(np.radians(2 * angle)) == pytest.approx(2)


@pytest.mark.parametrize("step", [
    Step(35), Step(-35), Step(-35, factor=20), Step(30, percent=50),
    Step(-30, percent=50, shear_first=False)])
def test_picture_and_objects_move_together(step):
    """A black square of the picture stays inside the square drawn over it."""
    pixels = np.full((200, 300), 255, dtype=np.uint8)
    pixels[60:100, 120:160] = 0  # from 100 to 140 upwards
    box = ShearBox.of_picture(pixels)
    box.objects.append(shape("square", (120, 100), (160, 140)))
    for _ in range(2):  # also in a second step
        box = box.deformed(step)
        left, right, bottom, top = box.extent
        rows, columns = np.nonzero(box.picture < 128)
        x = left + (columns + 0.5) * (right - left) / box.picture.shape[1]
        y = top - (rows + 0.5) * (top - bottom) / box.picture.shape[0]
        points = box.objects[0][:-1]
        assert x.mean() == pytest.approx(points[:, 0].mean(), abs=0.01 * (right - left))
        assert y.mean() == pytest.approx(points[:, 1].mean(), abs=1)
        assert (right - left) == pytest.approx(np.ptp(box.frame[:, 0]), rel=0.01)


def test_large_pictures_are_reduced():
    box = ShearBox.of_picture(np.zeros((3000, 4000, 3), dtype=np.uint8))
    assert box.picture.shape == (750, 1000, 3)
    with pytest.raises(ValueError, match="too wide"):
        for _ in range(3):
            box = box.deformed(Step(percent=10))


def shear_drag(tool, start, end, release=True):
    tool.canvas.draw()
    for name, place, button in (("button_press_event", start, 1),
                                ("motion_notify_event", end, None),
                                ("button_release_event", end, 1))[:3 if release else 2]:
        x, y = tool.axes[0].transData.transform(place)
        tool.canvas.callbacks.process(name, MouseEvent(name, tool.canvas, x, y, button=button))


def test_draw_and_deform_in_the_shear_box(window):
    window.strain_panel.shear_wanted.emit()
    tool = window.shear
    assert tool.isVisible() and not tool.next_button.isEnabled()
    shear_drag(tool, (50, 50), (150, 150))
    np.testing.assert_allclose(tool.start.objects[0].max(axis=0), [150, 150], atol=1e-6)
    shear_drag(tool, (50, 50), (50.5, 50.5))  # only a click
    choose(tool.shape, "line")
    shear_drag(tool, (350, 250), (900, 900))  # out of the box: until its edge
    assert len(tool.start.objects) == 2
    np.testing.assert_allclose(tool.start.objects[1][-1], [400, 300], atol=1e-6)
    tool.undo_button.click()
    tool.angle.setValue(45)
    assert "γ = 1.00" in tool.message.text() and "R = 2.62" in tool.message.text()
    assert "at 32°" in tool.message.text()
    # The same scale on both sides.
    tool.canvas.draw()
    scales = [ax.transData.transform([(0, 0), (100, 100)]) for ax in tool.axes]
    np.testing.assert_allclose(*(np.diff(scale, axis=0) for scale in scales), rtol=0.01)
    # Shear back in a second step: the circle returns.
    tool.next_button.click()
    assert tool.angle.value() == 0 and tool.back_button.isEnabled()
    tool.angle.setValue(-45)
    assert "it stays a circle" in tool.message.text()
    np.testing.assert_allclose(tool.result.objects[0].max(axis=0), [150, 150], atol=1e-6)
    tool.back_button.click()
    assert tool.angle.value() == 45 and not tool.back_button.isEnabled()
    tool.factor.setValue(10)
    assert "not the same at every height" in tool.message.text()
    tool.open_picture(file("objects.png"))
    assert tool.start.picture.shape[:2] == (600, 800) and tool.angle.value() == 0
    tool.percent.setValue(50)
    assert tool.result.picture.shape[:2] == (300, 1600)
    tool.open_picture(file("ellipses.csv"))  # not a picture
    assert "ellipses.csv" in tool.message.text() and tool.start.picture is not None
    tool.clear_button.click()
    assert tool.start.picture is None and not tool.start.objects


def test_save_the_shear_box(window, tmp_path):
    window.shear.save_figure(tmp_path / "a.png")
    assert (tmp_path / "a.png").exists()


# Map

MARGINS = ("43°02'W", "42°58'W", "22°31.5'S", "22°28.5'S")
WIDTH = MAP["size"][0] - 1  # of the picture, to find a point on its back side


def map_sets():
    planes, lines = read_located(file("stations.csv"), "stations")
    return planes, lines


def drawn_map(sets, options=None, selected=None, size=(6, 6)):
    figure = Figure(figsize=size, layout="constrained")
    FigureCanvasAgg(figure)
    return draw_map(figure, sets, selected or sets[0], options or MapOptions(),
                    StereonetOptions(), RoseOptions())


def test_stations_are_the_same_as_in_the_library():
    for item, expected in zip(map_sets(), read_stations(file("stations.csv"), "both")):
        found = item.stations
        assert np.array_equal(found.x, expected.x) and np.array_equal(found.y, expected.y)
        assert np.array_equal(found.data.vector, expected.data.vector)
        assert found.system == expected.system == "geographic"


def test_change_add_and_save_stations(tmp_path):
    planes, _ = map_sets()
    assert planes.text(0, 2) == "22°29.771'S"
    planes.set_value(0, 2, "22°29.771'S")  # the same text does not change the value
    assert not planes.changed
    planes.set_value(1, 2, "-22.123456")  # more places than the table shows
    planes.set_value(1, 2, planes.text(1, 2))
    assert planes.values[1, 2] == -22.123456
    planes.set_value(0, 3, "43°02.5'W")
    planes.add("N30E/30SE 22°30'S 43°01'W")
    np.testing.assert_allclose(planes.values[-1], [120, 30, -22.5, -43 - 1 / 60])
    for text in ("120/30", "120/30 22°30'S", "120/30 95°S 43°W", "120/30 43°W 22°S"):
        with pytest.raises(ValueError):
            planes.add(text)
    assert len(planes) == 25
    for decimal, name in ((".", "a.csv"), (",", "b.csv"), (".", "c.xlsx")):
        planes.save(tmp_path / name, decimal=decimal)
        again, = read_located(tmp_path / name, "planes")
        np.testing.assert_allclose(again.values, planes.values, atol=1e-6)
    metres = DataSet("m", "lines", system="UTM 23K")
    metres.add("210/25 683200,5 7461300")
    np.testing.assert_allclose(metres.values, [[210, 25, 683200.5, 7461300]])
    metres.save(tmp_path / "m.csv")
    again, = read_located(tmp_path / "m.csv", "lines", "UTM 23K")
    assert np.array_equal(again.values, metres.values) and again.system == "UTM 23K"
    with pytest.raises(ValueError):
        DataSet("a", "faults", system="UTM 23K")
    turned = rotated_set(planes, Line(0, 0), 20)
    assert turned.system == "geographic"
    assert np.array_equal(turned.values[:, 2:], planes.values[:, 2:])


def test_open_files_with_coordinates(app, tmp_path):
    dialog = OpenDialog(file("stations.csv"))
    dialog.accept()
    assert [(item.kind, len(item)) for item in dialog.result_sets] == [
        ("planes", 24), ("lines", 8)]
    path = tmp_path / "utm.csv"
    path.write_text("E;N;trend;plunge\n683.200,5;7.461.300;20;30\n")
    dialog = OpenDialog(path)
    dialog.accept()
    assert not dialog.result_sets and "system" in dialog.message.text()
    dialog.system.setText("UTM 23K")
    dialog.accept()
    np.testing.assert_allclose(dialog.result_sets[0].values, [[20, 30, 683200.5, 7461300]])
    path.write_text("lat,lon,dip direction,dip\n22.5,43°10',120,30\n")
    dialog = OpenDialog(path)
    choose(dialog.sector, "SW")
    dialog.accept()
    np.testing.assert_allclose(dialog.result_sets[0].values, [[120, 30, -22.5, -43 - 1 / 6]])
    choose(dialog.places, None)
    dialog.accept()
    assert dialog.result_sets[0].system is None


def test_map_shows_every_station_at_its_place():
    planes, lines = map_sets()
    view, report = drawn_map([planes, lines])
    assert "planes, n = 24" in report and "outside" not in report
    view.ax.figure.canvas.draw()
    for item in (planes, lines):
        stations = item.stations
        for row in range(len(item)):
            place = view.ax.transData.transform((stations.x[row], stations.y[row]))
            np.testing.assert_allclose(
                view.place(*place), (stations.x[row], stations.y[row]), atol=1e-9)
            assert view.station_at(*place) == (item, row)
    planes.visible = lines.visible = False
    assert drawn_map([planes, lines])[0] is None
    assert drawn_map([planes, lines])[1] != NO_STATIONS
    assert drawn_map([DataSet("a", "planes", [[1, 2]])]) == (None, NO_STATIONS)


def test_margins_only_hide():
    planes, lines = map_sets()
    view, report = drawn_map([planes, lines], MapOptions(margins=MARGINS))
    np.testing.assert_allclose(view.limits, (-43 - 2 / 60, -42 - 58 / 60, -22.525, -22.475))
    x, y = planes.stations.x, planes.stations.y
    west, east, south, north = view.limits
    outside = ((x < west) | (x > east) | (y < south) | (y > north)).sum()
    assert 0 < outside < 24 and f"{outside} outside the margins" in report
    assert len(planes) == 24
    for margins in (("a", "b", "c", "d"), MARGINS[1::-1] + MARGINS[2:]):
        view, report = drawn_map([planes], MapOptions(margins=margins))
        assert view is not None and "Margins of the map:" in report


def test_only_one_coordinate_system():
    planes, _ = map_sets()
    metres = DataSet("m", "lines", [[10, 20, 683200, 7461300], [10, 20, 683900, 7461900]],
                     system="UTM 23K")
    view, report = drawn_map([planes, metres], selected=metres)
    assert view.sets == [metres] and "stations, planes: not shown" in report
    view, report = drawn_map([planes, metres], selected=planes)
    assert view.sets == [planes] and "m: not shown" in report


def test_diagrams_do_not_change_the_map():
    planes, _ = map_sets()
    before = drawn_map([planes])[0].limits
    options = MapOptions(diagrams=[
        MapDiagram(kind, planes, -43.04, -22.54, "geographic", 25)  # beyond the stations
        for kind in ("stereonet", "rose")])
    view, _ = drawn_map([planes], options)
    assert view.limits == before and len(view.diagrams) == 2
    view.ax.figure.canvas.draw()
    for _, ax in view.diagrams:
        box = ax.get_window_extent()
        assert box.width / view.ax.figure.dpi * 25.4 == pytest.approx(25, abs=0.5)
        middle = view.place((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)
        np.testing.assert_allclose(middle, (-43.04, -22.54), atol=1e-4)
    assert view.diagram_at(*view.ax.transData.transform((-43.04, -22.54))) is options.diagrams[1]


@pytest.mark.parametrize("size", [(6.4, 6.4), (9, 4), (4, 7), (3.5, 3.5)])
def test_nothing_of_the_map_is_cut(size):
    planes, lines = map_sets()
    view, _ = drawn_map([planes, lines], size=size)
    figure = view.ax.figure
    figure.canvas.draw()  # once, as in the window
    for box in (view.ax.get_tightbbox(), view.ax.get_legend().get_window_extent()):
        assert box.x0 >= 0 and box.y0 >= 0
        assert box.x1 <= figure.bbox.width and box.y1 <= figure.bbox.height


def back_side(points):
    return [(WIDTH - x, y) for x, y in points]


@pytest.fixture(params=[False, True], ids=["front", "back"])
def map_tool(request, window):
    """Window with a map, its two corners, and the points of the stations."""
    tool, back = window.map_picture, request.param
    window.map_panel.stations_wanted.emit()
    assert tool.isVisible() and tool.help.text() == "Open the picture of a map"
    tool.open_picture(file("map_back.png" if back else "map.png"))
    assert tool.target == "corners"
    points = map_points(generate()["stations"][1])
    corners = [MAP["northwest"], MAP["southeast"]]
    if back:
        points, corners = back_side(points), back_side(corners)
    for corner in corners:
        picture_click(tool, *corner)
    assert tool.target == "station"
    if back:
        assert "Back side of the map" in tool.help.text()
        tool.back.setChecked(True)
    assert "four margins" in tool.help.text() and not tool.background.isEnabled()
    for field, text in zip(tool.margins.fields, MARGINS):
        field.setText(text)
    assert not tool.message.text() and tool.background.isEnabled()
    return tool, points


EXPECTED = map_sets()[0].values[list(MAP["rows"])]


def test_click_and_type_stations(window, map_tool):
    from PySide6 import QtTest
    from PySide6.QtCore import Qt
    tool, points = map_tool
    for i, (point, row) in enumerate(zip(points, EXPECTED)):
        assert f"Station {i + 1}: click" in tool.help.text()
        picture_click(tool, 300, 300)
        picture_click(tool, *point)  # moves it, while the measurement is missing
        picture_click(tool, *point, double=True)
        assert len(tool.points["station"]) == (i % 4) + 1
        if i == 1:
            tool.entry.setText("400/95")
            tool.type_measurement()
            assert tool.missing and tool.message.text()
        tool.entry.setText(f"{row[0]:g}/{row[1]:g}")
        QtTest.QTest.keyClick(tool.entry, Qt.Key.Key_Return)
        assert not tool.missing and tool.isVisible()
        if i == 3:
            tool.add.click()  # the next ones go to the same data
            assert window.sets[0].system == "geographic" and len(window.sets[0]) == 4
            assert window.tabs.currentWidget() is window.map
    tool.add.click()
    assert len(window.sets) == 1 and not window.errors
    # The picture has whole pixels, and the file has 0.001' in each coordinate.
    np.testing.assert_allclose(window.sets[0].values, EXPECTED, atol=1e-6)


def test_places_for_open_data(window, map_tool):
    tool, points = map_tool
    choose(tool.mode, "set")
    assert "Open planes or lines" in tool.help.text()
    window.add_set(read_data(file("map_planes.csv"), "planes"))
    assert "Row 1 of 6, 109/40" in tool.help.text()
    for point in points[:2]:
        picture_click(tool, *point)
    tool.undo_button.click()
    assert "Row 2 of 6, 353/27" in tool.help.text()
    picture_click(tool, *points[1])
    tool.add.click()
    assert "Row 3 of 6, 87/33" in tool.help.text()
    for point in points[2:]:
        picture_click(tool, *point)
    picture_click(tool, 300, 300)  # there are no more rows
    assert "All the rows" in tool.help.text() and len(tool.points["station"]) == 4
    tool.add.click()
    assert [len(item) for item in window.sets] == [6, 6]
    np.testing.assert_allclose(window.sets[1].values, EXPECTED, atol=1e-6)
    assert window.sets[0].system is None and window.sets[1].name == "map_planes, map"
    assert "already" in tool.help.text() and not tool.add.isEnabled()


def test_places_keep_the_other_columns_and_the_declination(window, map_tool):
    tool, points = map_tool
    data = read_data(file("map_planes.csv"), "planes")
    item = DataSet("a", "planes", data.values, extra=(["bed"], [[b] for b in "ababab"]))
    item.set_declination(-20)
    window.add_set(item)
    window.filter.column.setCurrentText("bed")
    window.filter.values.item(1).setCheckState(QtCore.Qt.CheckState.Unchecked)
    choose(tool.mode, "set")
    assert "Row 1 of 6" in tool.help.text()  # the filter does not change the places
    for part in (points[:2], points[2:]):
        for point in part:
            picture_click(tool, *point)
        tool.add.click()
    located = window.sets[1]
    assert len(window.sets) == 2 and located.extra[:, 0].tolist() == list("ababab")
    assert located.declination == -20
    np.testing.assert_allclose(located.values[:, :2], item.whole.values)


def test_exit_is_in_the_file_menu_and_asks_first(window):
    file_menu = next(menu for menu in window.menuBar().findChildren(QtWidgets.QMenu)
                     if menu.title() == "File")
    assert file_menu.actions()[-1].text() == window.exit_action.text() == "Exit"
    assert window.exit_action.menuRole() == QtGui.QAction.MenuRole.NoRole
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    window.selected.add("110/20")
    window.answer = False
    window.exit_action.trigger()
    assert window.isVisible() and len(window.questions) == 1
    window.answer = True
    window.exit_action.trigger()
    assert not window.isVisible()


def test_messages_are_not_erased_by_the_menus(window, outcrops, tmp_path):
    window.add_set(outcrops)
    window.set_filter("lithology", ["schist"])
    window.save_data(tmp_path / "test.csv")
    QtWidgets.QApplication.sendEvent(window, QtGui.QStatusTipEvent(""))
    QtWidgets.QApplication.processEvents()
    assert window.message.isVisible()
    assert window.message.text() == "Saved: test.csv (all the rows, without the filter)"


@pytest.mark.parametrize("tab, name, kind", [
    ("stereonet", "outcrops.csv", "planes"), ("fabric", "joints.csv", "planes"),
    ("faults", "faults.csv", "faults"), ("strain", "veins.csv", "veins")])
def test_legend_is_inside_the_figure(window, tab, name, kind):
    """One drawing is enough, in windows of any size."""
    for item in ([read_data(file(name), kind)] if tab != "stereonet"
                 else read_data(file(name), kind).separate("lithology")):
        window.add_set(item)
    plot = getattr(window, tab)
    window.tabs.setCurrentWidget(plot)
    sizes = [(width, height) for width in range(560, 1400, 120) for height in (500, 625, 875)]
    for width, height in [*sizes, (770, 670), (1050, 940), (1169, 913)]:
        plot.figure.set_size_inches(width / plot.figure.dpi, height / plot.figure.dpi)
        window.redraw()
        plot.canvas.draw()
        box = plot.figure.axes[0].get_legend().get_window_extent()
        assert box.x0 > -1 and box.y0 > -1, (width, height)
        assert box.x1 < width + 1 and box.y1 < height + 1, (width, height)


def test_what_is_missing_for_the_button(window, map_tool):
    """The instruction never asks for a button that is disabled."""
    tool, points = map_tool
    window.add_set(read_data(file("map_planes.csv"), "planes"))
    choose(tool.mode, "set")
    tool.margins.fields[2].clear()
    for point in points:
        picture_click(tool, *point)
    assert "four margins" in tool.help.text() and not tool.add.isEnabled()
    tool.margins.fields[2].setText(MARGINS[2])
    assert "All the rows have a place" in tool.help.text() and tool.add.isEnabled()
    tool.back.toggle()
    assert "Back side of the map" in tool.help.text() and not tool.add.isEnabled()
    tool.targets["corners"].setChecked(True)
    assert "Back side of the map" in tool.message.text()
    tool.back.toggle()
    tool.targets["station"].setChecked(True)
    assert "All the rows have a place" in tool.help.text() and tool.add.isEnabled()


def test_undo_stations(window, map_tool):
    tool, points = map_tool
    for point in points[:2]:
        picture_click(tool, *point)
        tool.entry.setText("120/30")
        tool.type_measurement()
    picture_click(tool, *points[2])
    for left, values in ((2, 2), (1, 1), (0, 0)):
        tool.undo_button.click()
        assert (len(tool.points["station"]), len(tool.values)) == (left, values)
        assert not tool.missing
    tool.undo_button.click()
    assert tool.target == "corners" and not tool.add.isEnabled()


def test_picture_of_the_clicks_under_the_map(window, map_tool):
    tool, points = map_tool
    picture_click(tool, *points[0])
    tool.entry.setText("109/40")
    tool.type_measurement()
    tool.add.click()
    tool.background.click()
    picture = window.map_panel.options.picture
    assert window.tabs.currentWidget() is window.map
    # The black point of station 1 is under its symbol, also from the back side.
    west, east, south, north = window.map_view.limits
    rows, columns = picture.pixels.shape[:2]
    x, y = window.sets[0].stations.x[0], window.sets[0].stations.y[0]
    column = (x - west) / (east - west) * columns - 0.5
    row = (north - y) / (north - south) * rows - 0.5
    dark = picture.pixels[round(row), round(column)]
    assert np.max(dark[:3]) < 0.1
    assert "Picture" not in window.results.toPlainText()


def map_event(window, name, x, y, button=1):
    canvas = window.map.canvas
    canvas.callbacks.process(name, MouseEvent(name, canvas, x, y, button=button))


def test_diagrams_with_the_mouse(window):
    for item in map_sets():
        window.add_set(item)
    assert window.tabs.currentWidget() is window.map
    panel = window.map_panel
    window.map.canvas.draw()
    first = window.map_view.ax.transData.transform((-43.01, -22.51))
    map_event(window, "button_press_event", *first)
    assert not panel.options.diagrams  # only after the button
    panel.place.click()
    map_event(window, "button_press_event", *first)
    diagram, = panel.options.diagrams
    assert not panel.place.isChecked() and diagram.item is window.sets[0]
    assert (diagram.x, diagram.y) == pytest.approx((-43.01, -22.51), abs=4e-4)  # a pixel
    window.map.canvas.draw()

    def pixel(x, y):  # the map can move by some pixels when it is drawn again
        return window.map_view.ax.transData.transform((x, y))

    map_event(window, "button_press_event", *pixel(-43.01, -22.51))
    for place in ((-42.995, -22.5), (-42.98, -22.49)):
        # It follows the mouse before the button is released.
        map_event(window, "motion_notify_event", *pixel(*place), button=None)
        assert (diagram.x, diagram.y) == pytest.approx(place, abs=4e-4)
        window.map.canvas.draw()
        box = window.map_view.diagrams[0][1].get_window_extent()
        assert ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2) == pytest.approx(
            tuple(pixel(diagram.x, diagram.y)), abs=0.5)
    map_event(window, "motion_notify_event", -5, -5, button=None)  # it stays on the map
    map_event(window, "button_release_event", -5, -5)
    # It is not held now.
    map_event(window, "motion_notify_event", *pixel(-42.995, -22.5), button=None)
    assert (diagram.x, diagram.y) == pytest.approx((-42.98, -22.49), abs=4e-4)
    window.map.canvas.draw()
    map_event(window, "button_press_event", *pixel(-42.98, -22.49), button=3)
    assert not panel.options.diagrams
    # A diagram of data that are closed goes away with them.
    panel.new_diagram(-43.0, -22.5, "geographic")
    window._select_set(window.sets[0])
    window.close_set()
    assert not panel.options.diagrams and not window.errors


def test_click_a_station_selects_its_row(window):
    for item in map_sets():
        window.add_set(item)
    window.map.canvas.draw()
    stations = window.sets[0].stations
    place = window.map_view.ax.transData.transform((stations.x[12], stations.y[12]))
    map_event(window, "button_press_event", *place)
    assert window.selected is window.sets[0] and window.view.currentIndex().row() == 12


def test_margins_and_picture_in_the_panel(window):
    window.add_set(map_sets()[0])
    panel = window.map_panel
    for field, text in zip(panel.margins.fields, MARGINS):
        field.setText(text)
        field.editingFinished.emit()
    assert window.map_view.limits[0] == pytest.approx(-43 - 2 / 60)
    assert "outside the margins" in window.results.toPlainText()
    panel.automatic.click()
    assert "outside" not in window.results.toPlainText() and panel.options.margins is None
    window.map_view.ax.set(xlim=(-43.02, -42.98), ylim=(-22.51, -22.49))
    window._use_zoom()
    np.testing.assert_allclose(window.map_view.limits, (-43.02, -42.98, -22.51, -22.49),
                               atol=1e-5)
    panel.automatic.click()
    window.open_background(file("map.png"))
    assert "four margins" in window.results.toPlainText()
    for field, text in zip(panel.picture_margins.fields, MARGINS):
        field.setText(text)
        field.editingFinished.emit()
    assert window.map_view.ax.images and "Picture" not in window.results.toPlainText()
    panel.remove_picture.click()
    assert not window.map_view.ax.images
    window.open_background(file("ellipses.csv"))
    assert "ellipses.csv" in window.errors[-1]


def test_stations_in_the_other_tabs(window):
    planes, lines = map_sets()
    window.add_set(planes)
    for tab in (window.stereonet, window.rose, window.fabric):
        window.tabs.setCurrentWidget(tab)
        assert "24" in window.results.toPlainText() and not window.errors


def test_new_stations_and_save_the_map(window, tmp_path, monkeypatch):
    from PySide6 import QtWidgets
    monkeypatch.setattr(QtWidgets.QInputDialog, "getText", lambda *_: ("UTM 23K", True))
    window.new_located_set("planes", True)
    item = window.selected
    assert item.system == "UTM 23K" and "683200 7461300" in window.entry.placeholderText()
    window.entry.setText("120/30 683200 7461300")
    window.entry.returnPressed.emit()
    assert len(item) == 1 and window.tabs.currentWidget() is window.map
    assert window.map_view.system == "UTM 23K"
    window.undo()
    assert not len(item) and window.map_view is None
    window.new_located_set("lines", False)
    window._change(lambda item: item.add("210/25 22°57.1'S 43°10.5'W"))
    assert window.map_view.system == "geographic"
    window.save_figure(tmp_path / "map.pdf")
    assert (tmp_path / "map.pdf").exists() and not window.errors


# Lineaments and stereonets on a picture

TRUE_LINES = np.array(LINEAMENTS["lines"], dtype=float)


def open_lineaments(window, north=True):
    tool = window.lineament_picture
    window.rose_panel.picture_wanted.emit()
    assert tool.isVisible() and tool.help.text() == "Open a picture"
    tool.open_picture(file("lineaments.png"))
    assert "Without the north" in tool.help.text() and not tool.add.isEnabled()
    *lines, arrow = lineament_ends()
    if north:
        tool.targets["north"].setChecked(True)
        assert "1 of 2" in tool.help.text()
        for end in arrow:
            picture_click(tool, *end)
        assert tool.target == "lineament" and tool.turned == pytest.approx(-12)
        assert "Without the north" not in tool.help.text()
    return tool, lines


def test_click_lineaments(window):
    tool, lines = open_lineaments(window)
    for i, line in enumerate(lines[:5], start=1):
        assert f"Lineament {i}, 1 of 2" in tool.help.text()
        first, second = line[::(-1) ** i]  # from any end
        picture_click(tool, *first)
        picture_click(tool, *first)  # the same place again is not a line
        picture_click(tool, *second)
        picture_click(tool, *second, double=True)
    picture_click(tool, *lines[5][0])  # not complete: it goes on after adding
    tool.add.click()
    item, = window.sets
    assert window.tabs.currentWidget() is window.rose and item.columns == ("azimuth", "length")
    assert not window.rose_panel.options.polar and "Lineament 6, 2 of 2" in tool.help.text()
    assert not tool.add.isEnabled()
    picture_click(tool, *lines[5][1])
    for line in lines[6:]:
        for end in line:
            picture_click(tool, *end)
    tool.add.click()
    assert len(window.sets) == 1 and not window.errors
    np.testing.assert_allclose(item.values, TRUE_LINES, atol=0.02)
    columns = {"azimuth": "azimuth", "length": "length"}
    saved = read_data(file("lineaments.csv"), "directions", columns=columns)
    np.testing.assert_array_equal(saved.values, TRUE_LINES)


def test_lineaments_with_a_sense_and_without_north(window):
    tool, lines = open_lineaments(window, north=False)
    choose(tool.mode, "senses")
    assert "its start" in tool.help.text()
    for line in (lines[0], lines[0][::-1]):
        for end in line:
            picture_click(tool, *end)
    assert "azimuth 223" in tool.message.text()
    tool.add.click()
    np.testing.assert_allclose(window.sets[0].values, [[43, 150], [223, 150]], atol=0.02)
    assert window.rose_panel.options.polar
    choose(tool.mode, "axes")  # other settings, other data
    for end in lines[0][::-1]:
        picture_click(tool, *end)
    tool.add.click()
    assert [len(item) for item in window.sets] == [2, 1]
    assert window.sets[1].values[0, 0] == pytest.approx(43, abs=0.02)


@pytest.mark.parametrize("north", range(0, 360, 45))
def test_north_of_the_picture(window, north):
    """The arrow is shown pointing up, in any direction that it has on the picture."""
    tool, _ = open_lineaments(window, north=False)
    a = np.radians(north)
    tool.targets["north"].setChecked(True)
    ends = np.array([(400, 300), (400 + 100 * np.sin(a), 300 - 100 * np.cos(a))])
    for end in ends:
        picture_click(tool, *end)
    start, tip = tool.view.transform(ends)
    np.testing.assert_allclose(tip - start, (0, -100), atol=1e-6)
    b = a + np.radians(70)
    for end in ((400, 300), (400 + 90 * np.sin(b), 300 - 90 * np.cos(b))):
        picture_click(tool, *end)
    tool.add.click()
    np.testing.assert_allclose(window.sets[0].values, [[70, 90]], atol=0.02)
    tool.undo_button.click()
    assert tool.target == "north" and not tool.turned


def test_wrong_north(window):
    tool, lines = open_lineaments(window, north=False)
    tool.targets["north"].setChecked(True)
    for _ in range(2):
        picture_click(tool, 100, 100)
    for end in lines[0]:
        picture_click(tool, *end)
    assert "the same" in tool.help.text() and not tool.add.isEnabled()


NET_LINES = np.array(STEREONET["lines"], dtype=float)


def net_pixels(lines, west, east, projection="equal_area", hemisphere="lower"):
    """Pixels of lines on a picture of a stereonet, also if it is not level."""
    west, east = np.array(west, dtype=float), np.array(east, dtype=float)
    half = (east - west) / 2
    x, y = project(lines, projection, hemisphere)
    return (west + east) / 2 + np.outer(x, half) + np.outer(y, (half[1], -half[0]))


def open_stereonet(window):
    tool = window.stereonet_picture
    window.stereonet_panel.picture_wanted.emit()
    tool.open_picture(file("stereonet.png"))
    assert tool.target == "diameter" and "west end" in tool.help.text()
    return tool


@pytest.mark.parametrize("mode", ["lines", "poles"])
def test_read_a_stereonet(window, mode):
    tool = open_stereonet(window)
    choose(tool.mode, mode)
    for end in (STEREONET["west"], STEREONET["east"]):
        picture_click(tool, *end)
    assert tool.target == "point" and "dashed circle" in tool.help.text()
    lines = Line(*NET_LINES.T)
    points = net_pixels(lines, STEREONET["west"], STEREONET["east"])
    picture_click(tool, 30, 30)
    assert "outside the circle" in tool.message.text() and not tool.points["point"]
    for number, point in enumerate(points[:4], start=1):
        picture_click(tool, *point)
        assert f"Point {number}:" in tool.message.text()
    tool.add.click()
    assert "Point 5" in tool.help.text() and not tool.add.isEnabled()
    for point in points[4:]:
        picture_click(tool, *point)
    tool.add.click()
    item, = window.sets
    assert window.tabs.currentWidget() is window.stereonet and not window.errors
    assert item.kind == ("lines" if mode == "lines" else "planes")
    expected = lines if mode == "lines" else Plane.from_vector(lines.vector)
    assert (len(item), angle_between(item.data, expected).max() < 0.01) == (10, True)


@pytest.mark.parametrize("projection, hemisphere", [
    ("equal_angle", "lower"), ("equal_area", "upper"), ("orthographic", "upper"),
    ("kavraiskii", "lower")])
def test_read_other_nets(window, projection, hemisphere):
    """Also on a picture that is not level."""
    tool, lines = open_stereonet(window), Line(*NET_LINES.T)
    choose(tool.projection, projection)
    choose(tool.hemisphere, hemisphere)
    west, east = (60, 230), (440, 290)
    for point in (west, east, *net_pixels(lines, west, east, projection, hemisphere)):
        picture_click(tool, *point)
    assert "Picture turned" in tool.message.text()
    level = tool.view.transform([west, east])
    assert level[0, 1] == pytest.approx(level[1, 1])
    tool.add.click()
    assert angle_between(window.sets[0].data, lines).max() < 0.05


def test_ends_of_the_diameter(window):
    tool = open_stereonet(window)
    picture_click(tool, *STEREONET["east"])
    tool.targets["point"].setChecked(True)
    picture_click(tool, 250, 250)  # the diameter comes first
    assert "diameter first" in tool.help.text() and not tool.points["point"]
    tool.targets["diameter"].setChecked(True)
    picture_click(tool, *STEREONET["west"])
    picture_click(tool, 250, 250)
    assert "west end, on the left" in tool.help.text() and not tool.points["point"]
    tool.targets["diameter"].setChecked(True)
    for end in (STEREONET["west"], STEREONET["east"]):
        picture_click(tool, *end)
    picture_click(tool, 250, 260)
    assert "Point 1: " in tool.message.text() and tool.add.isEnabled()
    tool.targets["diameter"].setChecked(True)  # a smaller circle, without the point
    for end in ((300, 260), (400, 260)):
        picture_click(tool, *end)
    assert "outside" in tool.help.text() and not tool.add.isEnabled()


@pytest.mark.parametrize("name", ["lineament_picture", "stereonet_picture"])
def test_reading_starts_again(window, name):
    tool = getattr(window, name)
    tool.open_beside()
    tool.open_picture(file("stereonet.png"))
    for _ in range(2):
        for point in ((40, 260), (460, 260), (200, 200), (300, 200)):
            picture_click(tool, *point)
        tool.add.click()
        tool.clear_button.click()
        assert not tool.add.isEnabled() and not tool._done
    assert [len(item) for item in window.sets] == [2, 2]


def test_margin_of_axis_1_in_the_window(window):
    window.add_set(read_data(file("foliation.csv"), "planes"))
    window.add_set(read_data(file("fold.csv"), "planes"))
    controls, results = window.stereonet_panel.controls, window.results
    assert not controls["margin"].isEnabled() and "First" in controls["margin"].toolTip()
    controls["statistics"].setChecked(True)
    assert "95% margin" not in results.toPlainText()
    controls["margin"].setChecked(True)
    assert str(girdle_axis(read_planes(file("fold.csv")))) in results.toPlainText()
    labels = window.net.ax.get_legend_handles_labels()[1]
    assert "Axis 1, 95% of the draws" in labels
    window._select_set(window.sets[0])
    assert "only for girdles" in results.toPlainText()
    assert window.stereonet_panel.state()["margin"] is True
    controls["statistics"].setChecked(False)
    assert "Error margin" not in results.toPlainText() and not controls["margin"].isEnabled()


def test_real_data_in_the_window(window):
    dialog = OpenDialog(file("real/weissenstein_beds.csv"))
    dialog.accept()
    assert len(dialog.result_sets) == 1 and not dialog.notes
    window.add_set(dialog.result_sets[0])
    assert len(window.selected) == 719 and "polarity" in window.selected.extra_names
    # The map finds the overturned beds.
    window.tabs.setCurrentWidget(window.map)
    panel = window.map_panel
    assert (panel.column.currentText(), panel.value.currentText()) == ("polarity", "overturned")
    counts = "(planes, n = 719): 5 horizontal, 12 vertical"
    assert f"{counts}, 133 overturned" in window.results.toPlainText()
    panel.value.setCurrentIndex(panel.value.findData("upright"))
    assert f"{counts}, 569 overturned" in window.results.toPlainText()
    panel.column.setCurrentIndex(panel.column.findData("sheet"))
    assert panel.value.currentData() is None and "overturned" not in window.results.toPlainText()
    state = panel.state()
    panel.column.setCurrentIndex(0)
    assert panel.options.overturned == ("", None) and not panel.value.isEnabled()
    panel.restore(state)
    assert panel.options.overturned == ("sheet", None)
    panel.restore({})
    window.redraw()
    assert panel.options.overturned is None and panel.value.currentText() == "overturned"
    symbols = panel.controls["symbols"]
    symbols.setCurrentIndex(symbols.findData("fabric8"))
    assert not panel.column.isEnabled() and "horizontal" not in window.results.toPlainText()
    symbols.setCurrentIndex(0)
    window.set_filter("polarity", ["overturned"])
    window.tabs.setCurrentWidget(window.stereonet)
    assert "n = 133" in window.results.toPlainText()


def test_foliation_on_the_map(window, tmp_path):
    dialog = OpenDialog(file("real/weissenstein_beds.csv"))
    dialog.accept()
    beds = dialog.result_sets[0]
    window.add_set(beds)
    foliation = DataSet("S1", "planes", [[10, 50, 47.25, 7.5], [10, 0, 47.26, 7.51]],
                        system="geographic")
    window.add_set(foliation)
    window.tabs.setCurrentWidget(window.map)
    panel = window.map_panel
    assert window.selected is foliation and panel.surface.isEnabled()
    panel.surface.setCurrentIndex(panel.surface.findData("foliation"))
    assert (foliation.surface, beds.surface) == ("foliation", "bedding")
    assert "133 overturned" in window.results.toPlainText()
    assert foliation.derive("a").surface == "foliation"
    window.list.setCurrentRow(0)
    assert panel.surface.currentData() == "bedding"
    path = tmp_path / "a.pyfabric"
    window.save_project(path)
    window.open(path)
    assert [item.surface for item in window.sets] == ["bedding", "foliation"]
    # The foliation has no overturned beds, and the only symbol of Fabric8 has no kinds.
    window.list.setCurrentRow(0)
    panel.surface.setCurrentIndex(panel.surface.findData("foliation"))
    assert "overturned" not in window.results.toPlainText() and not panel.column.isEnabled()
    symbols = panel.controls["symbols"]
    symbols.setCurrentIndex(symbols.findData("fabric8"))
    assert not panel.surface.isEnabled() and "n = 719" in window.results.toPlainText()


def test_convert_coordinates(window, tmp_path):
    tool = window.convert_tool
    tool.open_beside()
    assert not tool.button.isEnabled() and "with coordinates" in tool.message.text()
    metres = DataSet("m", "planes", [[10, 20, 683000, 7461000], [30, 40, 684000, 7462000]],
                     system="UTM 23K", extra=(["site"], [["a"], ["b"]]))
    window.add_set(metres)
    assert (tool.source.zone.currentData(), tool.source.side.currentData()) == (23, "S")
    tool.button.click()
    assert "Choose the datum of the data" in tool.message.text() and len(window.sets) == 1
    choose(tool.source.datum, "SAD 69")
    tool.button.click()
    assert "new coordinates" in tool.message.text()
    choose(tool.target.datum, "SIRGAS 2000")
    tool.button.click()
    new = window.selected
    assert new.name == "m, SIRGAS 2000" and (new.system, new.datum) == ("geographic", "SIRGAS 2000")
    assert "Accuracy: 5 m" in tool.message.text() and window.tabs.currentWidget() is window.map
    assert "Convert coordinates" in window.results.toPlainText()  # the other is not shown
    np.testing.assert_allclose(new.values[0], [10, 20, -22.949546, -43.215612], atol=1e-6)
    assert new.extra.tolist() == [["a"], ["b"]] and metres.values[0, 2] == 683000
    # The choices stay for the next one, and UTM uses the zone of the data.
    assert tool.data.currentData() is metres and tool.source.datum.currentData() == "SAD 69"
    choose(tool.target.kind, True)
    assert not tool.target.side.isEnabled()
    tool.button.click()
    assert window.selected.system == "SIRGAS 2000 / UTM 23S"
    np.testing.assert_allclose(window.selected.values[0, 2:], [682955.38, 7460954.36], atol=0.01)
    # The data tell what they know.
    tool.data.setCurrentIndex(1)
    assert tool.source.datum.currentData() == "SIRGAS 2000" and not tool.message.text()
    choose(tool.target.datum, "other")
    tool.target.code.setText("x")
    tool.button.click()
    assert "Write the EPSG code" in tool.message.text()
    tool.target.code.setText("29193")
    tool.button.click()
    assert window.selected.system == "SAD 69 / UTM 23S"
    np.testing.assert_allclose(window.selected.values[0, 2:], [683000, 7461000], atol=0.01)
    tool.data.setCurrentIndex(3)
    assert tool.source.text() == "SAD 69 / UTM 23S"
    choose(tool.target.datum, "WGS 84")
    choose(tool.target.kind, False)
    tool.button.click()
    assert "different datums: SIRGAS 2000, WGS 84" in window.results.toPlainText()
    path = tmp_path / "a.pyfabric"
    window.save_project(path)
    window.open(path)
    assert [item.datum for item in window.sets] == [None, "SIRGAS 2000", None, None, "WGS 84"]


@pytest.mark.parametrize("name", ["convert_tool", "rotation", "declination", "calculator"])
def test_tools_grow_for_a_long_message(window, name):
    for item in read_located(file("stations.csv"), "stations"):
        window.add_set(item)
    tool = getattr(window, name)
    tool.open_beside()
    QtWidgets.QApplication.processEvents()
    button = tool.close_button.height()
    assert tool.height() <= max(tool.sizeHint().height(), 420)  # not taller than it needs
    tool.message.setText("A long message that needs several lines to be written. " * 5)
    for _ in range(5):
        QtWidgets.QApplication.processEvents()
    message = tool.message
    assert message.height() >= message.heightForWidth(message.width())
    assert tool.close_button.height() == button


def test_old_message_goes_and_choices_stay(window):
    for item in read_located(file("stations.csv"), "stations"):
        window.add_set(item)
    tool = window.convert_tool
    tool.open_beside()
    choose(tool.source.datum, "SAD 69")
    tool.button.click()
    assert "new coordinates" in tool.message.text()
    tool.close()
    tool.open_beside()
    assert not tool.message.text() and tool.source.datum.currentData() == "SAD 69"
    window.rotation.open_beside()
    window.rotation.button.click()
    assert window.rotation.message.text()
    window.rotation.close()
    window.rotation.open_beside()
    assert not window.rotation.message.text()


def test_gis_files_in_the_window(window, tmp_path, monkeypatch):
    for item in read_located(file("stations.csv"), "stations"):
        window.add_set(item)
    window.list.setCurrentRow(0)
    item, asked = window.sets[0], []
    path = tmp_path / "beds.gpkg"

    def answer(text):
        return lambda *args: (asked.append(args[2]), (text, bool(text)))[1]
    monkeypatch.setattr(QtWidgets.QInputDialog, "getItem", answer(""))
    window.save_data(path)
    assert len(asked) == 1 and not path.exists() and item.datum is None
    monkeypatch.setattr(QtWidgets.QInputDialog, "getItem", answer("SIRGAS 2000"))
    window.save_data(path)
    assert len(asked) == 2 and path.exists() and item.datum == "SIRGAS 2000"
    window.save_data(tmp_path / "beds.geojson")  # the datum is known now
    assert len(asked) == 2 and "to WGS 84, accuracy 1 m" in window.message.text()
    dialog = OpenDialog(path)
    assert dialog.kind.currentData() == "planes" and dialog.system.text() == "SIRGAS 2000"
    assert dialog.system.isVisibleTo(dialog) and dialog.system.isReadOnly()
    assert not dialog.sector.isVisibleTo(dialog) and not dialog.header.isVisibleTo(dialog)
    dialog.accept()
    new, = dialog.result_sets
    np.testing.assert_allclose(new.values, item.values)
    assert (new.system, new.datum, new.extra_names) == ("geographic", "SIRGAS 2000", ())
    window.convert(item, "SIRGAS 2000", "SIRGAS 2000 / UTM")
    window.selected.set_declination(-20)
    path = tmp_path / "metres.gpkg"
    window.save_data(path)
    dialog = OpenDialog(path)
    assert dialog.system.text() == "SIRGAS 2000 / UTM 23S" and not dialog.declination.isEnabled()
    dialog.accept()
    new, = dialog.result_sets
    assert new.system == "SIRGAS 2000 / UTM 23S" and new.declination == -20
    np.testing.assert_allclose(new.values, window.selected.values, atol=1e-6)
    assert not window.errors


def test_datum_for_metres(tmp_path):
    item = DataSet("m", "planes", [[10, 20, 683000, 7461000]], system="UTM 23K")
    assert item.full_system() is None and item.full_system("SAD 69") == "SAD 69 / UTM 23S"
    assert item.full_system("31983") == "SIRGAS 2000 / UTM 23S"
    with pytest.raises(ValueError, match="does not fit"):
        item.full_system("4326")
    item.system = "local"
    with pytest.raises(ValueError, match="write the EPSG code"):
        item.full_system("SAD 69")
    with pytest.raises(ValueError, match="with coordinates"):
        DataSet("a", "planes", [[10, 20]]).save(tmp_path / "a.gpkg")


def test_layers_and_name_to_save(window, tmp_path, monkeypatch):
    item = DataSet("a, SIRGAS 2000 / UTM 23S", "planes", [[10, 20, 683000, 7461000]],
                   system="SIRGAS 2000 / UTM 23S", extra=(["site"], [["007"]]))
    window.add_set(item)
    asked = []
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                        lambda *args: (asked.append(args), ("", ""))[1])
    window.choose_data_file()
    assert asked[0][2] == "a, SIRGAS 2000-UTM 23S.csv" and "*.gpkg" in asked[0][3]
    path = str(tmp_path / "one")
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                        lambda *args: (path, "GeoPackage (*.gpkg)"))
    window.choose_data_file()
    path += ".gpkg"
    base = sqlite3.connect(path)
    for command in (
            "CREATE TABLE two AS SELECT * FROM one",
            "INSERT INTO gpkg_contents SELECT 'two', data_type, 'two', '', last_change, 0, 0, "
            "0, 0, srs_id FROM gpkg_contents",
            "INSERT INTO gpkg_geometry_columns SELECT 'two', 'geom', 'POINT', srs_id, 0, 0 "
            "FROM gpkg_geometry_columns", "UPDATE two SET dip = 77"):
        base.execute(command)
    base.commit()
    base.close()
    dialog = OpenDialog(path)
    dialog.sheet.setCurrentIndex(1)
    dialog.accept()
    new, = dialog.result_sets
    assert new.name == "two" and new.values[0, 1] == 77 and "007" in new.extra[0]
    window._confirm = lambda text: True
    window.choose_data_file()
    assert "other layers" in window.errors[-1]


def test_the_type_chosen_when_saving(window, tmp_path, monkeypatch):
    window.add_set(DataSet("beds", "planes", [[10, 20, 683000, 7461000]],
                           system="SIRGAS 2000 / UTM 23S"))
    for name, chosen, saved in (
            ("a.csv", "GeoPackage (*.gpkg)", "a.gpkg"), ("b.csv", "Excel (*.xlsx)", "b.xlsx"),
            ("c.csv", "CSV (*.csv)", "c.csv"), ("d.gpkg", "CSV (*.csv)", "d.gpkg")):
        monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                            lambda *args: (str(tmp_path / name), chosen))
        window.choose_data_file()
        assert [one.name for one in tmp_path.iterdir()] == [saved]
        (tmp_path / saved).unlink()
    (tmp_path / "a.gpkg").write_text("mine")
    monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName",
                        lambda *args: (str(tmp_path / "a.csv"), "GeoPackage (*.gpkg)"))
    window._confirm = lambda text: False
    window.choose_data_file()
    assert (tmp_path / "a.gpkg").read_text() == "mine"


def test_saving_starts_in_the_last_folder(window, tmp_path, monkeypatch):
    window.add_set(DataSet("a", "planes", [[120, 30]]))
    asked = []

    def ask(answer):
        monkeypatch.setattr(QtWidgets.QFileDialog, "getSaveFileName", lambda *args: (
            asked.append(Path(args[2])), (str(answer) if answer else "", ""))[1])

    one, two = tmp_path / "one", tmp_path / "two"
    one.mkdir()
    two.mkdir()
    ask(one / "a.csv")
    window.choose_data_file()
    ask(two / "f.png")
    window.choose_figure_file()
    assert asked[-1] == one / "figure.png"
    ask(tmp_path / "missing" / "a.csv")  # not saved: the folder does not change
    window.choose_data_file()
    ask(None)  # cancelled
    window.shear.choose_figure_file()
    window.choose_project_file()
    assert window.errors and asked[-3:] == [
        two / "a.csv", two / "shear_box.png", two / "project.pyfabric"]
    ask(one / "p.pyfabric")
    window.choose_project_file()
    ask(None)
    window.choose_data_file()
    window.choose_project_file()  # a project has its own place
    assert asked[-2:] == [one / "a.csv", one / "p.pyfabric"]
    (one / "a.csv").unlink()
    (one / "p.pyfabric").unlink()
    one.rmdir()
    window.choose_data_file()  # the folder does not exist any more
    assert asked[-1] == Path("a.csv")


def test_the_message_is_below_the_data(window, app):
    window.show_message("Saved")
    for width in (1100, 1400):
        window.resize(width, 800)
        app.processEvents()
        text = window.message.mapTo(window, window.message.contentsRect().topLeft()).x()
        assert text == window.data_title.mapTo(window, QtCore.QPoint()).x() > 5


def test_shapefile_in_the_window(window, tmp_path):
    from test_gis import make_shapefile
    path = make_shapefile(tmp_path / "beds.shp", ("point", 683000, 7461000))
    dialog = OpenDialog(str(path))
    assert dialog.system.text() == "SIRGAS 2000 / UTM 23S" and dialog.system.isReadOnly()
    dialog.accept()
    item, = dialog.result_sets
    assert item.values.tolist() == [[120, 30, 683000, 7461000]]
    window.add_set(item)
    window.save_data(path)
    assert "cannot save beds.shp" in window.errors[-1]
    path.with_suffix(".prj").unlink()
    dialog = OpenDialog(str(path))
    assert not dialog.system.isReadOnly()
    dialog.system.setText("UTM 23K")
    dialog.accept()
    assert dialog.result_sets[0].system == "UTM 23K"


def test_scale_and_north_of_the_map(window, app):
    window.add_set(DataSet("a", "planes", [[10, 20, 683000, 7461000], [10, 20, 687000, 7464000]],
                           system="UTM 23K"))
    window.tabs.setCurrentWidget(window.map)
    app.processEvents()
    assert window.map_view.map._scale.bar()[0] == 1000
    text = window.results.toPlainText()
    assert "True north: 0.70° to the east of the top of the map" in text
    for name in ("scale", "north"):
        window.map_panel.controls[name].setChecked(False)
    assert window.map_view.map._scale is None
    window.add_set(DataSet("b", "planes", [[10, 20, 1, 2]], system="Local"))
    assert "True north: not known" in window.results.toPlainText()
    window.add_set(DataSet("c", "planes", [[10, 20, -22, -43]], system="geographic"))
    assert "True north" not in window.results.toPlainText()



def _zoom(plot):
    """Zoom all the axes of a tab, away from the middle. Returns the limits by name."""
    zooms = {}
    for ax in plot.figure.axes:
        if hasattr(ax, "_zoom_name"):
            west, east, south, north = limits_of(ax)
            width, height = east - west, north - south
            set_limits(ax, (west + 0.37 * width, west + 0.61 * width,
                            south + 0.41 * height, south + 0.63 * height))
            zooms[ax._zoom_name] = limits_of(ax)
    return zooms


def _shown(plot):
    return {ax._zoom_name: limits_of(ax) for ax in plot.figure.axes
            if hasattr(ax, "_zoom_name")}


def _same(first, second):
    return set(first) == set(second) and all(
        first[name] == pytest.approx(second[name], rel=1e-9) for name in first)


def _changes(box):
    """Functions that change a control to each other value, and back."""
    if isinstance(box, QtWidgets.QCheckBox):
        now = box.isChecked()
        return [lambda: box.setChecked(not now), lambda: box.setChecked(now)]
    if isinstance(box, QtWidgets.QComboBox):
        now = box.currentIndex()
        order = [i for i in range(box.count()) if i != now] + [now]
        return [lambda i=i: box.setCurrentIndex(i) for i in order]
    now = box.value()
    return [lambda: box.stepBy(1), lambda: box.setValue(now)]


#: Options that change the diagram or the units of its axes. They have their own zoom.
OTHER_DRAWING = {"diagram", "strain_from", "normalised", "logarithmic", "upper", "lower"}


@pytest.mark.parametrize("names, tab", [
    (["foliation", "lineation"], "stereonet"), (["fractures", "lineation"], "rose"),
    (["foliation", "lineation"], "fabric"), (["faults"], "faults"), (["stations"], "map"),
    (["quarter_folds"], "folds"), (["fold_upper", "fold_lower"], "folds"),
    *([[name], "strain"] for name in (
        "ellipses", "centres", "markers", "outlines", "veins", "ellipsoids"))])
def test_no_option_takes_the_zoom_away(window, app, names, tab):
    for name in names:
        for item in OpenDialog(file(f"{name}.csv")).load():
            window.add_set(item)
    window.tabs.setCurrentIndex(window._tab_names().index(tab))
    panel, plot = window._panels()[tab], window.tabs.currentWidget()
    whole = _shown(plot)
    zooms, tested = _zoom(plot), 0
    assert zooms and all(zooms[name] != whole[name] for name in zooms)
    for field, box in panel.controls.items():
        if not box.isEnabled() or field == "tilt":
            continue
        for change in _changes(box):
            change()
            shown, tested = _shown(plot), tested + 1
            assert field in OTHER_DRAWING or set(shown) == set(zooms), field
            for name in set(shown) & set(zooms):
                assert shown[name] == pytest.approx(zooms[name], rel=1e-9), field
        assert set(_shown(plot)) == set(zooms), field  # the zoom is back with its diagram
    assert tested > 2
    window.tabs.setCurrentIndex((window.tabs.currentIndex() + 1) % 7)
    window.tabs.setCurrentWidget(plot)
    assert _same(_shown(plot), zooms)
    plot.toolbar.home()
    window.redraw()
    assert _same(_shown(plot), whole)


def test_the_zoom_follows_a_fold_that_is_turned(window, app):
    for name in ("fold_upper", "fold_lower"):
        window.add_set(OpenDialog(file(f"{name}.csv")).load()[0])
    window.tabs.setCurrentWidget(window.folds)
    ax = window.folds.figure.axes[0]
    x, y = ax.lines[0].get_xydata()[40]
    set_limits(ax, (x - 1, x + 1, y - 0.5, y + 0.5))
    window.folds_panel.controls["tilt"].setValue(25)
    ax = window.folds.figure.axes[0]
    turned = ax.lines[0].get_xydata()[40]
    assert np.hypot(*(turned - (x, y))) > 0.1
    west, east, south, north = limits_of(ax)
    assert ((west + east) / 2, (south + north) / 2) == pytest.approx(tuple(turned))
    assert (east - west, north - south) == pytest.approx((2, 1))


def test_when_the_map_leaves_the_zoom(window, app):
    rows = [[10, 20, 683000, 7461000], [10, 20, 687000, 7464000]]
    window.add_set(DataSet("a", "planes", rows, system="UTM 23K"))
    window.tabs.setCurrentWidget(window.map)
    zoom = (682500, 683500, 7460500, 7461500)

    def limits():
        return window.map_view.limits

    set_limits(window.map_view.ax, zoom)
    window.add_set(DataSet("b", "planes", [[10, 20, 683100, 7461100]], system="UTM 23K"))
    assert limits() == zoom
    window.add_set(DataSet("c", "planes", [[10, 20, 700000, 7464000]], system="UTM 23K"))
    assert limits()[1] > 700000  # its only station is outside the zoom
    set_limits(window.map_view.ax, zoom)
    window.list.item(2).setCheckState(QtCore.Qt.CheckState.Unchecked)
    assert limits() == zoom
    window._use_zoom()
    assert limits() == zoom
    window.map_panel.set_margins(None)
    assert limits()[1] > 687000  # other margins were chosen


def test_a_project_is_opened_without_the_zoom_of_the_other(window, app, tmp_path):
    window.add_set(DataSet("a", "planes", [[10, 20], [30, 40]]))
    whole = _shown(window.stereonet)
    window.save_project(tmp_path / "a.pyfabric")
    _zoom(window.stereonet)
    window.open_project(tmp_path / "a.pyfabric")
    assert _shown(window.stereonet) == whole


def test_a_picture_that_is_turned_keeps_the_zoom(window, app):
    tool = window.picture
    tool.open_picture(file("fold.png"))
    tool.show()
    whole = limits_of(tool.ax)
    place = (300.0, 200.0)
    set_limits(tool.ax, (250, 350, 240, 160))
    tool.points["level"] = [(100.0, 100.0), (400.0, 130.0)]
    tool._show()
    assert tool.turned
    west, east, south, north = limits_of(tool.ax)
    assert ((west + east) / 2, (south + north) / 2) == pytest.approx(
        tuple(tool.view.transform(place)))
    assert (east - west, north - south) == pytest.approx((100, -80))
    tool.clear()
    assert limits_of(tool.ax) == pytest.approx((250, 350, 240, 160))
    tool.toolbar.home()
    assert limits_of(tool.ax) == pytest.approx(whole)
    set_limits(tool.ax, (250, 350, 240, 160))
    tool.open_picture(file("fold.png"))
    assert limits_of(tool.ax) == pytest.approx(whole)


def test_window_for_files(window, tmp_path, monkeypatch):
    attribute = QtCore.Qt.ApplicationAttribute.AA_DontUseNativeDialogs
    box = window.settings.file_window
    assert box.currentText() == "Of the system"
    try:
        box.setCurrentIndex(1)
        assert QtCore.QCoreApplication.testAttribute(attribute)
        assert Window().settings.file_window.currentData() == "own"
    finally:
        box.setCurrentIndex(0)
    assert not QtCore.QCoreApplication.testAttribute(attribute)
    started = []
    monkeypatch.setattr(QtWidgets.QFileDialog, "getOpenFileNames",
                        lambda *args: started.append(args[2]) or ([], ""))
    window.choose_files()
    (tmp_path / "a").mkdir()
    path = tmp_path / "a" / "b.csv"
    path.write_text("x,y\n0,0\n1,1\n2,0\n")
    window.recent.add(path)
    window.choose_files()
    path.unlink()
    path.parent.rmdir()
    window.choose_files()
    assert started[1:] == [str(path.parent.resolve()), ""]
