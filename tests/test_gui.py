"""Window: data sets, plots, dialog to open files, and actions with a simulated mouse."""

import os
import subprocess
import sys

import numpy as np
import pytest
from matplotlib.backend_bases import MouseEvent
from matplotlib.figure import Figure

from pyfabric import (
    Line, Plane, VollmerDiagram, WoodcockDiagram, angle_between, circular_statistics,
    fabric_indices, find_clusters, intersection, line_from_pitch, mean_orientation, pitch,
    plane_from_lines, project, read_lines, read_planes, rotate, significance, symmetry_plane,
)
from pyfabric.gui.calculate import OPERATIONS, calculate, group_sets, rotated_set
from pyfabric.gui.data import DataSet, read_data
from pyfabric.gui.plots import (
    FABRIC_DIAGRAMS, FabricOptions, RoseOptions, StereonetOptions, draw_fabric, draw_rose,
    draw_stereonet,
)

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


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

from PySide6 import QtCore, QtWidgets  # noqa: E402

from pyfabric.gui.open_dialog import OpenDialog, guess  # noqa: E402
from pyfabric.gui.window import Window  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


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
    (["dip", "dip", "dip_direction"], ("planes", 0)), ([], ("planes", 0))])
def test_guess(names, expected):
    assert guess(names) == expected


@pytest.mark.parametrize("name, kind, n", [
    ("foliation.csv", "planes", 50), ("lineation.csv", "lines", 50),
    ("fractures.csv", "directions", 80)])
def test_open_a_known_file(app, name, kind, n):
    dialog = OpenDialog(file(name))
    dialog.accept()
    assert dialog.result() == dialog.DialogCode.Accepted
    assert (dialog.result_set.kind, len(dialog.result_set)) == (kind, n)


def test_open_a_file_with_other_names(app, tmp_path):
    path = tmp_path / "field.csv"
    path.write_text("Outcrop 12\nstation;az;incl;B\n1;120,5;30;x\n2;118;95;y\n3;125;28;z\n")
    dialog = OpenDialog(path)
    dialog.header.setValue(2)
    dialog.accept()
    assert dialog.result_set is None and "choose the column" in dialog.message.text()
    for key, title in (("dip_direction", "B: az"), ("dip", "C: incl")):
        dialog.columns[key].setCurrentText(title)
    dialog.accept()
    assert "row 4: dip must be between 0 and 90" in dialog.message.text()
    dialog.skip.setChecked(True)
    dialog.accept()
    np.testing.assert_allclose(dialog.result_set.values, [[120.5, 30], [125, 28]])
    assert len(dialog.notes) == 1


def test_open_strike_with_the_right_hand_rule(app, tmp_path):
    path = tmp_path / "field.xlsx"
    import pandas as pd
    pd.DataFrame({"Strike": [30, 40], "Dip": [30, 50]}).to_excel(path, index=False)
    dialog = OpenDialog(path)
    dialog.accept()
    assert dialog.result_set is None and "two planes" in dialog.message.text()
    dialog.right_hand.setChecked(True)
    dialog.accept()
    np.testing.assert_allclose(dialog.result_set.values, [[120, 30], [130, 50]])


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
    np.testing.assert_allclose(dialog.load().values, [[90, 45], [180, 18]])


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
    assert "between 0 and 90" in window.statusBar().currentMessage()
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
    assert path.read_text() == text and "other columns" in window.questions[0]
    window.save_data(tmp_path / "other.csv")
    assert len(window.questions) == 1 and not window.errors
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
    assert "Click on the stereonet" in window.statusBar().currentMessage()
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


def test_core_does_not_need_the_window():
    code = "import sys, pyfabric, pyfabric.gui.plots; assert 'PySide6' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True, cwd=os.path.join(DATA, ".."))
