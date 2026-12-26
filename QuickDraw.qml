import QtQuick
import QtQuick.Controls

Item {
    id: root
    property var backend: null
    property var settings
    property bool editMode: false
    implicitWidth: 112
    implicitHeight: 46

    Button {
        id: trigger
        objectName: "quickDrawButton"
        anchors.fill: parent
        anchors.margins: 3
        text: root.backend ? root.backend.label : "闪抽"
        enabled: !root.editMode && root.backend !== null && root.backend.available
        Accessible.name: "SecRandom " + text
        Accessible.description: root.backend ? root.backend.detail : ""
        onClicked: if (enabled) root.backend.draw()
    }

    // A disabled button cannot receive hover events itself.
    HoverHandler { id: hover }
    ToolTip.visible: !root.editMode && hover.hovered && !!root.backend
    ToolTip.text: root.backend ? root.backend.detail : ""
    ToolTip.delay: 250
}
