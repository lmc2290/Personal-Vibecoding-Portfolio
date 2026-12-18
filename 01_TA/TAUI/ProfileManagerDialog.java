package TAUI;



import javax.swing.*;

import java.awt.*;

import java.util.ArrayList;

import java.util.List;



public class ProfileManagerDialog extends JDialog {

    private TAController controller;

    private String userId;

    private UserProfile profile;



    private JTextField nameField, collegeField, otherSkillsField;

    private JComboBox<String> genderCombo, gradeCombo;

    private JTextArea expArea;



    // [新增] 用于填写求职信模板的文本域

    private JTextArea coverLetterArea;



    // 技能复选框列表

    private List<JCheckBox> skillCheckBoxes;

    private final String[] SKILL_OPTIONS = {"Python", "Java", "MATLAB", "C", "C++", "JavaScript"};



    public ProfileManagerDialog(JFrame parent, TAController controller, String userId) {

        super(parent, "Personal Profile Management", true);

        this.controller = controller;

        this.userId = userId;

        this.profile = controller.getUserProfile(userId);

        initUI();

    }



    private void initUI() {

        setSize(500, 650);

        setLocationRelativeTo(getParent());

        setLayout(new BorderLayout());



        JTabbedPane tabbedPane = new JTabbedPane();



        // --- Tab 1: Basic Information ---

        JPanel baseInfoPanel = new JPanel(new GridLayout(4, 2, 10, 30));

        baseInfoPanel.setBorder(BorderFactory.createEmptyBorder(30, 30, 30, 30));



        baseInfoPanel.add(new JLabel("Full Name:"));

        nameField = new JTextField(profile.getName());

        baseInfoPanel.add(nameField);



        baseInfoPanel.add(new JLabel("Gender:"));

        genderCombo = new JComboBox<>(new String[]{"Male", "Female", "Other"});

        genderCombo.setSelectedItem(profile.getGender());

        baseInfoPanel.add(genderCombo);



        baseInfoPanel.add(new JLabel("Academic Grade:"));

        gradeCombo = new JComboBox<>(new String[]{"Undergraduate", "Postgraduate", "PhD"});

        gradeCombo.setSelectedItem(profile.getGrade());

        baseInfoPanel.add(gradeCombo);



        baseInfoPanel.add(new JLabel("College/School:"));

        collegeField = new JTextField(profile.getCollege());

        baseInfoPanel.add(collegeField);



        // --- Tab 2: Skills Selection ---

        JPanel skillTab = new JPanel(new BorderLayout(10, 10));

        skillTab.setBorder(BorderFactory.createEmptyBorder(20, 20, 20, 20));



        JPanel checkPanel = new JPanel(new GridLayout(0, 2, 5, 5));

        checkPanel.setBorder(BorderFactory.createTitledBorder("Core Technical Skills"));

        skillCheckBoxes = new ArrayList<>();



        List<String> savedSkills = profile.getSelectedSkills();

        for (String skill : SKILL_OPTIONS) {

            JCheckBox cb = new JCheckBox(skill);

            if (savedSkills != null && savedSkills.contains(skill)) cb.setSelected(true);

            skillCheckBoxes.add(cb);

            checkPanel.add(cb);

        }



        JPanel otherSkillPanel = new JPanel(new BorderLayout(5, 5));

        otherSkillPanel.add(new JLabel("Other Skills (e.g. AI, Graphic Design):"), BorderLayout.NORTH);

        otherSkillsField = new JTextField(profile.getOtherSkills());

        otherSkillPanel.add(otherSkillsField, BorderLayout.CENTER);



        skillTab.add(checkPanel, BorderLayout.CENTER);

        skillTab.add(otherSkillPanel, BorderLayout.SOUTH);



        // --- Tab 3: Experience ---

        JPanel expPanel = new JPanel(new BorderLayout());

        expPanel.setBorder(BorderFactory.createEmptyBorder(10, 10, 10, 10));

        expArea = new JTextArea(profile.getExperience());

        expArea.setLineWrap(true);

        expArea.setWrapStyleWord(true);

        expPanel.add(new JLabel("Relevant Experience:"), BorderLayout.NORTH);

        expPanel.add(new JScrollPane(expArea), BorderLayout.CENTER);



        // ==========================================

        // --- Tab 4: Cover Letter Template ---

        // ==========================================

        JPanel clPanel = new JPanel(new BorderLayout(10, 10));

        clPanel.setBorder(BorderFactory.createEmptyBorder(10, 10, 10, 10));





        String existingTemplate = profile.getCoverLetterTemplate() != null ? profile.getCoverLetterTemplate() : "";

        coverLetterArea = new JTextArea(existingTemplate);

        coverLetterArea.setLineWrap(true);

        coverLetterArea.setWrapStyleWord(true);



        clPanel.add(new JLabel("Default Cover Letter Template (Max 1000 chars):"), BorderLayout.NORTH);

        clPanel.add(new JScrollPane(coverLetterArea), BorderLayout.CENTER);



        tabbedPane.addTab("Basic Info", baseInfoPanel);

        tabbedPane.addTab("Skills", skillTab);

        tabbedPane.addTab("Experience", expPanel);

        tabbedPane.addTab("Cover Letter", clPanel);



        add(tabbedPane, BorderLayout.CENTER);



        // save button

        JButton saveBtn = new JButton("Save Profile");

        saveBtn.setPreferredSize(new Dimension(0, 50));

        saveBtn.setFont(new Font("Arial", Font.BOLD, 14));

        saveBtn.setBackground(new Color(51, 153, 255));

        saveBtn.setForeground(Color.WHITE);

        saveBtn.setOpaque(true);

        saveBtn.setBorderPainted(false);

        saveBtn.addActionListener(e -> handleSave());

        add(saveBtn, BorderLayout.SOUTH);

    }



    private void handleSave() {

        // ==========================================

        // 🛡️ Data Validation & Security Checks

        // ==========================================

        String clText = coverLetterArea.getText();



        // [修复]：把之前不小心删掉的长度校验加回来

        if (clText.length() > 1000) {

            JOptionPane.showMessageDialog(this, "Cover letter template is too long (Max 1000 characters).", "Validation Error", JOptionPane.ERROR_MESSAGE);

            return;

        }

        String inputName = nameField.getText().trim();

        String expText = expArea.getText();

        String otherSkillsText = otherSkillsField.getText();



        // 1. Regex Name Validation

        if (!DataValidator.isValidName(inputName)) {

            JOptionPane.showMessageDialog(this,

                    "Invalid Name!\nPlease use only English letters and spaces (2-50 characters).",

                    "Validation Error", JOptionPane.ERROR_MESSAGE);

            return;

        }



        // 2. Anti-Injection Security Check (防止恶意的经验和技能文本注入)

        if (DataValidator.containsMaliciousCharacters(expText) || DataValidator.containsMaliciousCharacters(otherSkillsText)) {

            JOptionPane.showMessageDialog(this,

                    "Security Alert: Potential malicious script or SQL keywords detected in your text!",

                    "Security Warning", JOptionPane.WARNING_MESSAGE);

            return;

        }

        // ==========================================



        profile.setName(inputName);

        profile.setGender((String) genderCombo.getSelectedItem());

        profile.setGrade((String) gradeCombo.getSelectedItem());

        profile.setCollege(collegeField.getText());



        List<String> selected = new ArrayList<>();

        for (JCheckBox cb : skillCheckBoxes) {

            if (cb.isSelected()) selected.add(cb.getText());

        }

        profile.setSelectedSkills(selected);

        profile.setOtherSkills(otherSkillsText);

        profile.setExperience(expText);



        // save cover letter

        profile.setCoverLetterTemplate(clText);



        controller.saveUserProfile(userId, profile);

        JOptionPane.showMessageDialog(this, "Profile and templates updated successfully!");

        dispose();

    }

}