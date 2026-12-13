BIOMECHANICS - คู่มือโครงการและสารบัญไฟล์
=========================================

1. โครงสร้างโครงการ
-------------------

  Build_Windows\
    สคริปต์สร้าง Android debug APK บน Windows และไฟล์แพ็กเกจเดิม
  Docs\
    เอกสารสถาปัตยกรรมและแผนภาพระบบ
  Install_APK\
    คู่มือนำ APK จาก Build_Windows ไปติดตั้งบนโทรศัพท์ Android
  Source\
    Frontend\   โปรเจกต์ Android
    Backend\    FastAPI และ pipeline วิเคราะห์วิดีโอ
    Models\     ไฟล์น้ำหนักโมเดล YOLO Pose

ไม่มี Chatbot ในซอร์สปัจจุบัน จึงไม่ได้สร้างโฟลเดอร์ Bot แยก
การแยก Backend กับ Model เป็นโฟลเดอร์จริง; Backend อ้างอิงโมเดลจาก Models\

2. เริ่มใช้งาน
--------------

2.1 Build Android APK บน Windows

ต้องติดตั้ง Android Studio/Android SDK และใช้ JDK 17 ขึ้นไป จากโฟลเดอร์ราก
เรียกสคริปต์:

  .\Build_Windows\build_windows.bat

สคริปต์เรียก Gradle ภายใต้ Source\Frontend\ และคัดลอก APK ใหม่ไปไว้ที่
Build_Windows\Biomechanics-App-debug.apk

หรือเปิด Source\Frontend\ ด้วย Android Studio แล้วรัน Gradle:

  .\gradlew.bat :app:assembleDebug
  .\gradlew.bat :app:testDebugUnitTest

2.2 Backend Server

เปิด PowerShell จากโฟลเดอร์ราก:

  cd Source\Backend
  py -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install -r requirements.txt
  python main.py

ค่าเริ่มต้น:
  - Server URL: http://localhost:8000
  - Health check: GET / หรือ GET /health
  - วิเคราะห์วิดีโอ: POST /analyze หรือ POST /analyze/{exercise}
  - Swagger UI: http://localhost:8000/docs

Android Emulator เชื่อมต่อ host ผ่าน http://10.0.2.2:8000
อุปกรณ์จริงใช้ http://<IP-ของ-PC>:8000 เมื่ออยู่เครือข่ายเดียวกัน

Backend ใช้โมเดลเริ่มต้นที่ Source\Models\yolo26l-pose.pt
config.py สร้าง path เริ่มต้นจากตำแหน่งไฟล์ config จึงไม่ขึ้นกับ current
working directory; สามารถ override ด้วย environment variable YOLO_MODEL_NAME
หรือ MODEL_DIR ได้

2.3 การตั้งค่าลับและเครื่องพัฒนา

Source\Frontend\.env.example เป็นตัวอย่างสำหรับ Secrets Gradle plugin เท่านั้น
ห้ามใส่ secret จริงในไฟล์ตัวอย่างหรือเผยแพร่ไฟล์ .env
Source\Frontend\local.properties มี path ของ Android SDK เฉพาะเครื่อง
และไม่ควรแชร์ไปยังเครื่องอื่น

3. รายละเอียดไฟล์ตามหมวด
------------------------

3.1 Build_Windows\

  build_windows.bat
    สร้าง debug APK ด้วย Gradle จาก Source\Frontend และคัดลอกผลลัพธ์มายัง
    โฟลเดอร์นี้; ส่งต่อรหัสข้อผิดพลาดหาก build ไม่สำเร็จ
  Biomechanics-App.apk
    APK ที่มีอยู่ก่อนการจัดโครงสร้าง; อาจไม่ใช่ build ล่าสุด
  Biomechanics-App.rar
    archive เดิมของโครงการ เก็บไว้เป็นแพ็กเกจต้นฉบับ ไม่ใช่ตำแหน่งซอร์สหลัก
  Biomechanics-App-debug.apk
    ผลลัพธ์ที่จะถูกสร้างเมื่อเรียก build_windows.bat สำเร็จ

3.2 Docs\

  Biomechanics_System_Architecture_Paper.md
    ภาพรวมสถาปัตยกรรม API, การวิเคราะห์ชีวกลศาสตร์, การเก็บประวัติ และ UI
  Biomechanics_System_Flow.drawio
    แผนภาพ flow ของระบบ เปิด/แก้ไขได้ด้วย diagrams.net (draw.io)

3.3 Source\Frontend\ - Android Client

  settings.gradle.kts
    กำหนดชื่อโครงการและโมดูล Android :app
  build.gradle.kts
    plugins ระดับ root ของ Gradle
  gradle.properties
    ค่ากำหนด Gradle/JVM
  gradle\libs.versions.toml
    เวอร์ชัน dependencies และ plugin aliases
  gradle\wrapper\gradle-wrapper.properties, gradle-wrapper.jar
    เวอร์ชัน Gradle และตัว wrapper
  gradlew, gradlew.bat
    สคริปต์เรียก Gradle บนระบบ Unix-like และ Windows
  .gitignore
    กฎละเว้น cache, build, local.properties และ secret ของ Android project
  .env.example
    ตัวอย่างค่าที่ Secrets Gradle plugin อ่านได้
  local.properties
    ค่า Android SDK สำหรับเครื่องปัจจุบัน
  metadata.json
    metadata ประกอบโปรเจกต์
  assets\.aistudio\.gitignore
    กฎละเว้นไฟล์ของพื้นที่ AI Studio
  .idea\
    project/run configuration ของ Android Studio
  .gradle\, .kotlin\, build\
    cache และผลลัพธ์ build ที่สร้างโดย Gradle/IDE

  app\build.gradle.kts
    ตั้งค่า Android app, SDK, signing, Compose, plugins และ dependencies
  app\proguard-rules.pro
    กฎ ProGuard/R8 สำหรับ build
  app\.gitignore
    กฎละเว้น build output ระดับโมดูล
  app\src\main\AndroidManifest.xml
    permissions, launcher Activity และ FileProvider
  app\src\main\java\com\example\MainActivity.kt
    จุดเริ่มต้น Activity และประกอบ UI หลัก

  app\src\main\java\com\example\data\api\
    ApiService.kt - Retrofit health check และ multipart video analysis
    ProgressRequestBody.kt - รายงานความคืบหน้าการอัปโหลด
    RetrofitClient.kt - สร้าง Retrofit/OkHttp client
  app\src\main\java\com\example\data\backend\
    BackendService.kt - facade ระหว่าง UI กับ backend/repository
  app\src\main\java\com\example\data\local\
    AnalysisEntity.kt - Room entity ตาราง analysis_history
    AnalysisDao.kt - query เพิ่ม/ลบ/อ่านและ observe ประวัติ
    AppDatabase.kt - Room database และ schema migration
  app\src\main\java\com\example\data\model\
    AnalysisModels.kt - DTO ผลวิเคราะห์และคำแนะนำ JSON/Moshi
    IntensityLevel.kt - ระดับความเข้มข้นที่ UI ใช้
  app\src\main\java\com\example\data\repository\
    BiomechanicsRepository.kt - ประสาน API, fallback, history และไฟล์วิดีโอ
  app\src\main\java\com\example\ui\
    MainViewModel.kt - state และ logic สำหรับผู้ใช้ วิเคราะห์ และประวัติ
    HomeScreen.kt - หน้าหลักและแท็บออกกำลังกาย/ประวัติ/โปรไฟล์
    LoginScreen.kt - หน้าจอเข้าสู่ระบบ/เลือกผู้ใช้
  app\src\main\java\com\example\ui\components\
    CameraViewSelector.kt - เลือกมุมกล้อง
    FixCard.kt - แสดงข้อผิดพลาดและคำแนะนำ
    HistoryBottomSheet.kt - แสดงและเลือกรายการประวัติ
    IntensityViews.kt - badge และ gauge ระดับความเข้มข้น
    MetricBox.kt - แสดงค่าตัวชี้วัด
    ServerConfigDialog.kt - ตั้งค่า URL ของ Backend
    TutorialVideoModal.kt - หน้าต่างวิดีโอสอนท่า
    VideoPlayerCard.kt - เล่นวิดีโอผลการวิเคราะห์
  app\src\main\java\com\example\ui\theme\
    Color.kt, Theme.kt, Type.kt - สี ธีม และตัวอักษร
  app\src\main\res\
    drawable\, mipmap-*\ - ไอคอนแอป
    raw\tutorial_pushup.mp4, tutorial_squat.mp4 - วิดีโอสอนท่าที่ฝังในแอป
    values\colors.xml, strings.xml, themes.xml - สี ข้อความ และธีม Android
    xml\backup_rules.xml, data_extraction_rules.xml - กฎ backup
    xml\file_paths.xml - path ที่ FileProvider อนุญาต

  app\src\test\
    ExampleUnitTest.kt - ตัวอย่าง local unit test
    ExampleRobolectricTest.kt - ตัวอย่าง Robolectric test
    GreetingScreenshotTest.kt และ screenshots\greeting.png - screenshot test
  app\src\androidTest\
    ExampleInstrumentedTest.kt - ตัวอย่างทดสอบบนอุปกรณ์/emulator

3.4 Source\Backend\ - Application Server

  main.py
    FastAPI app, health endpoints, รับวิดีโอ และคืนผลวิเคราะห์
  config.py
    host/port, static output directory, keypoint indices,
    เกณฑ์ชีวกลศาสตร์ และ path ไปยังโมเดลใน Source\Models\
  requirements.txt
    Python dependencies ของ FastAPI, Ultralytics, OpenCV และงานประมวลผล
  README.md
    คู่มือติดตั้งและรายละเอียด Backend
  models\__init__.py
    ประกาศ Python package models
  models\response_schemas.py
    Pydantic response schemas สำหรับผลวิเคราะห์และ health check
  services\__init__.py
    ประกาศ Python package services
  services\pose_detector.py
    โหลด YOLO Pose และตรวจจับ keypoints
  services\kinematics.py
    คำนวณมุม ระยะ แนวลำตัว และกรองสัญญาณ
  services\rep_counter.py
    state machine สำหรับนับรอบการออกกำลังกาย
  services\form_evaluator.py
    ประเมินฟอร์มและระดับความเข้มข้น
  services\form_overlay.py
    วาด skeleton, keypoints และ HUD ลงบนวิดีโอ
  services\video_processor.py
    ประสาน detector, kinematics, counter และ evaluator ต่อเฟรม
  test_biomechanics_scenarios.py
    ทดสอบสถานการณ์ฟอร์มวิดพื้นและสควอท
  test_form_evaluator.py
    ทดสอบการประเมินฟอร์ม
  test_target_locking.py
    ทดสอบการเลือก/ติดตามเป้าหมาย
  static\
    วิดีโอ annotated ที่สร้างจากการประมวลผล
  __pycache__\
    Python bytecode cache ที่สร้างอัตโนมัติ

3.5 Source\Models\ - Model Weights

  yolo26l-pose.pt
    โมเดลหลักที่ config.py ใช้เป็นค่าเริ่มต้น
  yolo26l-pose-backup.pt
    สำเนาเดิมจาก Backend; ตรวจ SHA-256 ก่อนย้ายแล้วพบว่าตรงกับโมเดลหลัก
    เก็บไว้เพื่อรักษาไฟล์เดิม ไม่ได้ถูกเรียกใช้โดย config

3.6 Install_APK\

  README.txt
    ขั้นตอนคัดลอกและติดตั้ง APK บนโทรศัพท์ Android ผ่านไฟล์หรือ ADB

4. ลำดับการทำงาน
----------------
1) ผู้ใช้เลือกวิดีโอและท่าจาก Android Client
2) MainViewModel เรียก BackendService; Retrofit ส่ง multipart request
3) FastAPI ส่งเฟรมให้ PoseDetector ซึ่งโหลดโมเดลจาก Source\Models\
4) services คำนวณชีวกลศาสตร์ นับรอบ ประเมินฟอร์ม และสร้างวิดีโอ overlay
5) Backend ส่งผล JSON และ URL วิดีโอกลับไปยังแอป
6) แอปแสดงผลและบันทึกประวัติลง Room

5. หมายเหตุ
-----------
- เปิด Android project ที่ Source\Frontend\, ไม่ใช่โฟลเดอร์รากของ repository
- โฟลเดอร์ Build_Windows มี APK เก่าซึ่งอาจไม่ตรงกับซอร์สปัจจุบัน;
  ใช้ build_windows.bat เพื่อสร้าง APK ใหม่
- Install_APK ใช้สำหรับขั้นตอนติดตั้งแอปบนโทรศัพท์ ไม่ใช่การ deploy เว็บไซต์
- Build/cache, __pycache__ และวิดีโอใน static เป็นผลลัพธ์ที่สร้างอัตโนมัติ
  ไม่ควรแก้ไขด้วยมือ
