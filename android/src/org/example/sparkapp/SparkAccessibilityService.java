package org.example.sparkapp;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;

public class SparkAccessibilityService extends AccessibilityService {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private BroadcastReceiver receiver;
    private String targetPackage;
    private String message;
    private List<String> friends = new ArrayList<>();
    private List<String> messageTabKeywords = new ArrayList<>();
    private List<String> searchKeywords = new ArrayList<>();
    private List<String> sendKeywords = new ArrayList<>();
    private int currentIndex = 0;
    private int step = 0;
    private int retry = 0;
    private boolean running = false;

    @Override
    public void onServiceConnected() {
        AccessibilityServiceInfo info = new AccessibilityServiceInfo();
        info.eventTypes = AccessibilityEvent.TYPES_ALL_MASK;
        info.feedbackType = AccessibilityServiceInfo.FEEDBACK_GENERIC;
        info.flags = AccessibilityServiceInfo.FLAG_REPORT_VIEW_IDS | AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS;
        info.notificationTimeout = 100;
        setServiceInfo(info);
        receiver = new BroadcastReceiver() {
            @Override
            public void onReceive(Context context, Intent intent) {
                String pkg = intent.getStringExtra("package");
                String msg = intent.getStringExtra("message");
                String friendStr = intent.getStringExtra("friends");
                String keywordStr = intent.getStringExtra("keywords");
                if (pkg == null || msg == null || friendStr == null) {
                    sendResult("failed", "参数缺失");
                    return;
                }
                targetPackage = pkg;
                message = msg;
                friends.clear();
                for (String item : friendStr.split("\\|\\|")) {
                    if (!item.trim().isEmpty()) {
                        friends.add(item.trim());
                    }
                }
                if (friends.isEmpty()) {
                    sendResult("failed", "好友为空");
                    return;
                }
                parseKeywords(keywordStr);
                running = true;
                currentIndex = 0;
                step = 0;
                retry = 0;
                runStep();
            }
        };
        IntentFilter filter = new IntentFilter();
        filter.addAction("SPARK_AUTOMATION");
        registerReceiver(receiver, filter);
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
    }

    @Override
    public void onInterrupt() {
    }

    private void runStep() {
        if (!running) {
            return;
        }
        AccessibilityNodeInfo root = getRootInActiveWindow();
        if (step == 0) {
            Intent launch = getPackageManager().getLaunchIntentForPackage(targetPackage);
            if (launch == null) {
                running = false;
                sendResult("failed", "未找到应用");
                return;
            }
            launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(launch);
            step = 1;
            retry = 0;
            scheduleNext(1500);
            return;
        }
        if (root == null) {
            scheduleRetry();
            return;
        }
        if (step == 1) {
            if (clickByAnyText(root, messageTabKeywords)) {
                step = 2;
                retry = 0;
                scheduleNext(1200);
            } else {
                scheduleRetry();
            }
            return;
        }
        if (step == 2) {
            if (clickByAnyText(root, searchKeywords)) {
                step = 3;
                retry = 0;
                scheduleNext(1200);
            } else {
                scheduleRetry();
            }
            return;
        }
        if (step == 3) {
            if (setTextOnEditable(root, friends.get(currentIndex))) {
                step = 4;
                retry = 0;
                scheduleNext(1200);
            } else {
                scheduleRetry();
            }
            return;
        }
        if (step == 4) {
            if (clickByTextOrDesc(root, friends.get(currentIndex))) {
                step = 5;
                retry = 0;
                scheduleNext(1200);
            } else {
                scheduleRetry();
            }
            return;
        }
        if (step == 5) {
            if (setTextOnEditable(root, message)) {
                step = 6;
                retry = 0;
                scheduleNext(800);
            } else {
                scheduleRetry();
            }
            return;
        }
        if (step == 6) {
            if (clickByAnyText(root, sendKeywords)) {
                step = 7;
                retry = 0;
                scheduleNext(1200);
            } else {
                scheduleRetry();
            }
            return;
        }
        if (step == 7) {
            performGlobalAction(GLOBAL_ACTION_BACK);
            currentIndex++;
            if (currentIndex >= friends.size()) {
                running = false;
                sendResult("success", "ok");
                return;
            }
            step = 1;
            retry = 0;
            scheduleNext(1200);
        }
    }

    private void scheduleNext(long delayMs) {
        handler.postDelayed(new Runnable() {
            @Override
            public void run() {
                runStep();
            }
        }, delayMs);
    }

    private void scheduleRetry() {
        retry++;
        if (retry > 6) {
            running = false;
            sendResult("failed", "未找到控件");
            return;
        }
        scheduleNext(1000);
    }

    private boolean clickByAnyText(AccessibilityNodeInfo root, List<String> keywords) {
        for (String text : keywords) {
            AccessibilityNodeInfo node = findByTextOrDesc(root, text);
            if (node == null) {
                continue;
            }
            if (node.isClickable()) {
                node.performAction(AccessibilityNodeInfo.ACTION_CLICK);
                return true;
            }
            AccessibilityNodeInfo parent = node.getParent();
            while (parent != null) {
                if (parent.isClickable()) {
                    parent.performAction(AccessibilityNodeInfo.ACTION_CLICK);
                    return true;
                }
                parent = parent.getParent();
            }
        }
        return false;
    }

    private boolean clickByTextOrDesc(AccessibilityNodeInfo root, String text) {
        AccessibilityNodeInfo node = findByTextOrDesc(root, text);
        if (node == null) {
            return false;
        }
        if (node.isClickable()) {
            node.performAction(AccessibilityNodeInfo.ACTION_CLICK);
            return true;
        }
        AccessibilityNodeInfo parent = node.getParent();
        while (parent != null) {
            if (parent.isClickable()) {
                parent.performAction(AccessibilityNodeInfo.ACTION_CLICK);
                return true;
            }
            parent = parent.getParent();
        }
        return false;
    }

    private AccessibilityNodeInfo findByTextOrDesc(AccessibilityNodeInfo root, String text) {
        ArrayDeque<AccessibilityNodeInfo> queue = new ArrayDeque<>();
        queue.add(root);
        while (!queue.isEmpty()) {
            AccessibilityNodeInfo node = queue.removeFirst();
            CharSequence t = node.getText();
            CharSequence d = node.getContentDescription();
            if (t != null && t.toString().contains(text)) {
                return node;
            }
            if (d != null && d.toString().contains(text)) {
                return node;
            }
            for (int i = 0; i < node.getChildCount(); i++) {
                AccessibilityNodeInfo child = node.getChild(i);
                if (child != null) {
                    queue.add(child);
                }
            }
        }
        return null;
    }

    private boolean setTextOnEditable(AccessibilityNodeInfo root, String text) {
        AccessibilityNodeInfo node = findEditable(root);
        if (node == null) {
            return false;
        }
        Bundle args = new Bundle();
        args.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text);
        return node.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args);
    }

    private AccessibilityNodeInfo findEditable(AccessibilityNodeInfo root) {
        ArrayDeque<AccessibilityNodeInfo> queue = new ArrayDeque<>();
        queue.add(root);
        while (!queue.isEmpty()) {
            AccessibilityNodeInfo node = queue.removeFirst();
            if (node.isEditable()) {
                return node;
            }
            for (int i = 0; i < node.getChildCount(); i++) {
                AccessibilityNodeInfo child = node.getChild(i);
                if (child != null) {
                    queue.add(child);
                }
            }
        }
        return null;
    }

    private void sendResult(String status, String message) {
        Intent intent = new Intent("SPARK_RESULT");
        intent.putExtra("status", status);
        intent.putExtra("message", message);
        sendBroadcast(intent);
    }

    private void parseKeywords(String payload) {
        String defaultMessageTab = "消息";
        String defaultSearch = "搜索";
        String defaultSend = "发送";
        messageTabKeywords.clear();
        searchKeywords.clear();
        sendKeywords.clear();
        messageTabKeywords.add(defaultMessageTab);
        searchKeywords.add(defaultSearch);
        sendKeywords.add(defaultSend);
        if (payload == null || payload.trim().isEmpty()) {
            return;
        }
        String[] blocks = payload.split(";;");
        for (String block : blocks) {
            String[] parts = block.split("=", 2);
            if (parts.length != 2) {
                continue;
            }
            String key = parts[0].trim();
            String value = parts[1].trim();
            List<String> target = null;
            if ("message_tab".equals(key)) {
                target = messageTabKeywords;
            } else if ("search".equals(key)) {
                target = searchKeywords;
            } else if ("send".equals(key)) {
                target = sendKeywords;
            }
            if (target == null) {
                continue;
            }
            target.clear();
            for (String item : value.split("\\|")) {
                String v = item.trim();
                if (!v.isEmpty()) {
                    target.add(v);
                }
            }
            if (target.isEmpty()) {
                if ("message_tab".equals(key)) {
                    target.add(defaultMessageTab);
                } else if ("search".equals(key)) {
                    target.add(defaultSearch);
                } else if ("send".equals(key)) {
                    target.add(defaultSend);
                }
            }
        }
    }
}
