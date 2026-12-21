import QtCore
import QtQuick
import QtQuick.Controls.Basic

Rectangle {
    id: root
    width: 1440
    height: 900
    color: colors.base

    Settings {
        id: colors
        location: Qt.resolvedUrl("appearance/palette.ini")
        category: "Colors"
        property string base: "#2e3440"
        property string surface: "#3b4252"
        property string text: "#eceff4"
        property string muted: "#bdc5d1"
        property string accent: "#a6b0bf"
        property string warning: "#ebcb8b"
        property string error: "#f2a3ab"
        property string success: "#a3be8c"
    }

    readonly property string lockFont: "MonaspiceNe Nerd Font Mono"
    // Hyprlock lays out widgets in framebuffer pixels, not Qt logical pixels.
    readonly property real px: 1 / Screen.devicePixelRatio
    property date now: new Date()
    property bool editingUser: !userModel.lastUser
    property bool authenticating: false
    property bool failed: false
    property string status: ""
    property string pamMessage: ""

    function submit() {
        if (authenticating)
            return;
        if (!username.text.length) {
            editingUser = true;
            username.forceActiveFocus();
            return;
        }
        failed = false;
        pamMessage = "";
        status = password.length ? "Checking…" : "Touch reader";
        authenticating = true;
        options.checked = false;
        sddm.login(username.text, password.text, sessionModel.lastIndex);
        password.clear();
    }

    Image {
        anchors.fill: parent
        source: "appearance/lock.jpg"
        fillMode: Image.PreserveAspectCrop
    }

    Timer {
        interval: 60000 - root.now.getSeconds() * 1000 - root.now.getMilliseconds()
        running: true
        onTriggered: {
            root.now = new Date();
            restart();
        }
    }

    component LockLabel: Text {
        anchors.horizontalCenter: parent.horizontalCenter
        color: colors.text
        font.family: root.lockFont
        textFormat: Text.PlainText
        horizontalAlignment: Text.AlignHCenter
        style: Text.Raised
        styleColor: colors.base
    }

    LockLabel {
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -82 * root.px
        font.pixelSize: Math.round(96 * root.px)
        font.bold: true
        text: String(root.now.getHours() % 12 || 12).padStart(2, "0") + "\n"
            + String(root.now.getMinutes()).padStart(2, "0")
    }

    LockLabel {
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: 52 * root.px
        font.pixelSize: Math.round(16 * 96 / 72 * root.px)
        text: root.now.toLocaleString(Qt.locale(), "AP  ·  ddd, MMM dd")
    }

    Rectangle {
        id: field
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        // The reference's 244 × 42 size excludes its 2 px outside border.
        anchors.bottomMargin: parent.height * 0.12 - 2 * root.px
        width: Math.min(parent.width, 248 * root.px)
        height: 46 * root.px
        radius: height / 2
        color: colors.surface
        border.width: 2 * root.px
        border.pixelAligned: false
        border.color: {
            if (root.authenticating) return colors.success;
            if (root.failed) return colors.error;
            if (keyboard.capsLock) return colors.warning;
            return colors.accent;
        }

        TextField {
            id: username
            anchors.fill: parent
            visible: root.editingUser
            text: userModel.lastUser
            horizontalAlignment: TextInput.AlignHCenter
            font.family: root.lockFont
            font.pixelSize: Math.round(10 * 96 / 72 * root.px)
            color: colors.text
            background: null
            selectByMouse: true
            Accessible.name: "Username"
            onAccepted: {
                if (text.length) {
                    root.editingUser = false;
                    password.forceActiveFocus();
                }
            }
        }

        TextField {
            id: password
            anchors.fill: parent
            visible: !root.editingUser
            readOnly: root.authenticating
            horizontalAlignment: TextInput.AlignHCenter
            echoMode: TextInput.Password
            color: "transparent"
            selectionColor: "transparent"
            selectedTextColor: "transparent"
            cursorDelegate: Item {}
            background: null
            Accessible.name: "Password"
            Accessible.description: "Press Enter with a password, or leave blank and press Enter to use your fingerprint."
            onAccepted: root.submit()
            onTextEdited: {
                root.failed = false;
                root.status = "";
            }
        }

        Text {
            anchors.centerIn: parent
            visible: root.editingUser ? !username.length : !password.length
            text: root.editingUser ? "Username" : "Password"
            font: username.font
            color: colors.text
        }

        Row {
            anchors.centerIn: parent
            visible: password.visible
            spacing: 3 * root.px
            Repeater {
                model: Math.min(password.length, 19)
                Rectangle {
                    width: 8 * root.px
                    height: width
                    radius: width / 2
                    color: colors.text
                }
            }
        }
    }

    LockLabel {
        anchors.top: field.bottom
        anchors.topMargin: 6 * root.px
        width: Math.min(parent.width - 16, 560)
        visible: root.status.length > 0
        text: root.status
        color: root.failed ? colors.error : colors.text
        font.pixelSize: 14
        wrapMode: Text.Wrap
        Accessible.name: text
    }

    component Action: Button {
        id: action
        flat: true
        padding: 8
        font.family: root.lockFont
        font.pixelSize: 13
        contentItem: Text {
            text: action.text
            font: action.font
            color: action.activeFocus || action.hovered ? colors.text : colors.muted
            style: Text.Outline
            styleColor: colors.base
        }
        background: Rectangle {
            radius: 4
            color: action.activeFocus || action.hovered ? colors.surface : "transparent"
            border.color: colors.accent
            border.width: action.visualFocus ? 1 : 0
        }
    }

    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 8
        enabled: !root.authenticating
        Action {
            text: "Other user"
            visible: options.checked
            onClicked: {
                options.checked = false;
                root.editingUser = true;
                root.failed = false;
                root.status = "";
                password.clear();
                username.forceActiveFocus();
                username.selectAll();
            }
        }
        Action {
            text: "Restart"
            visible: options.checked && sddm.canReboot
            onClicked: sddm.reboot()
        }
        Action {
            text: "Power off"
            visible: options.checked && sddm.canPowerOff
            onClicked: sddm.powerOff()
        }
        Action {
            id: options
            text: "Options"
            checkable: true
            onToggled: {
                if (!checked)
                    (root.editingUser ? username : password).forceActiveFocus();
            }
        }
    }

    Connections {
        target: sddm
        function onInformationMessage(message) {
            root.pamMessage = message;
            root.status = message;
        }
        function onLoginFailed() {
            root.authenticating = false;
            root.failed = true;
            root.status = root.pamMessage || "Login failed. Try again.";
            password.forceActiveFocus();
        }
        function onLoginSucceeded() {
            root.status = "Opening…";
        }
    }

    Component.onCompleted: (editingUser ? username : password).forceActiveFocus()
}
