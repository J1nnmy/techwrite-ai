import streamlit as st
import os
from dspy_pipeline import BlogGenerator, OutlineGenerator, TopicPolisher

st.set_page_config(page_title="AI Tech Blog Generator", page_icon="📝", layout="wide")


@st.cache_resource
def load_pipelines():
    blog_pipeline = BlogGenerator()
    model_path = "optimized_blog_generator.json"

    if os.path.exists(model_path):
        try:
            blog_pipeline.load(model_path)
            print(f"Successfully loaded optimized model from {model_path}")
        except Exception as e:
            print(f"Failed to load optimized model. Error: {e}")

    outline_pipeline = OutlineGenerator()
    topic_polisher   = TopicPolisher()
    return blog_pipeline, outline_pipeline, topic_polisher


blog_pipeline, outline_pipeline, topic_polisher = load_pipelines()

# ==========================================
# Session State
# ==========================================
if 'full_text' not in st.session_state:
    st.session_state.full_text = ""
if 'current_topic' not in st.session_state:
    st.session_state.current_topic = ""
if 'current_outline' not in st.session_state:
    st.session_state.current_outline = ""
if 'is_generated' not in st.session_state:
    st.session_state.is_generated = False
if 'ui_mode' not in st.session_state:
    st.session_state.ui_mode = "centered"
if 'topic_polished' not in st.session_state:
    # Tracks whether the current topic has been AI-polished,
    # so we can show a subtle "polished" indicator to the user.
    st.session_state.topic_polished = False


def reset_state():
    st.session_state.full_text      = ""
    st.session_state.is_generated   = False
    st.session_state.ui_mode        = "centered"
    st.session_state.topic_polished = False


# ==========================================
# View A: Initial Centered View
# ==========================================
if st.session_state.ui_mode == "centered":
    _, mid_col, _ = st.columns([1, 2, 1])

    with mid_col:
        st.title("📝 DSPy Tech Blog Generator")
        st.divider()

        st.subheader("1. Define Your Topic")

        # Topic input + Polish button on the same row
        input_col, polish_col = st.columns([5, 1])

        with input_col:
            topic_input = st.text_input(
                "Blog Topic",
                value=st.session_state.current_topic,
                placeholder="e.g., that pytorch thing that handles gradients",
                label_visibility="collapsed",
            )

        with polish_col:
            polish_btn = st.button("🪄 Polish", use_container_width=True,
                                   help="Let AI refine your vague idea into a precise, professional title")

        # Show a subtle badge if the topic was already polished
        if st.session_state.topic_polished and st.session_state.current_topic:
            st.caption("✨ Topic polished by AI — feel free to edit further")

        # Polish handler
        if polish_btn:
            if not topic_input.strip():
                st.warning("Please enter a topic idea first.")
            else:
                with st.spinner("Refining your topic..."):
                    try:
                        polished = topic_polisher(raw_topic=topic_input)
                        st.session_state.current_topic   = polished
                        st.session_state.topic_polished  = True
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to polish topic: {e}")

        st.markdown("<br>", unsafe_allow_html=True)
        st.subheader("2. Choose Your Outline Strategy")

        col_auto, col_manual = st.columns(2)

        with col_auto:
            if st.button("✨ Auto-Generate Outline", use_container_width=True):
                if not topic_input.strip():
                    st.warning("Please enter a Blog Topic first.")
                else:
                    with st.spinner("Analyzing topic..."):
                        try:
                            # Use whatever is currently in the input box
                            st.session_state.current_topic = topic_input
                            st.session_state.current_outline = outline_pipeline(topic=topic_input)
                            st.session_state.ui_mode = "split"
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to generate outline: {e}")

        with col_manual:
            if st.button("✏️ Write Outline Manually", use_container_width=True):
                st.session_state.current_topic = topic_input
                st.session_state.current_outline = "1. Introduction\n2. Core Concepts\n3. Code Implementation\n4. Conclusion"
                st.session_state.ui_mode = "split"
                st.rerun()


# ==========================================
# View B: Split-Pane Workspace
# ==========================================
elif st.session_state.ui_mode == "split":
    st.title("📝 DSPy Tech Blog Generator")
    st.divider()

    left_col, right_col = st.columns([1, 2.5])

    with left_col:
        st.subheader("⚙️ Configuration")

        # Topic row: input + inline polish button
        topic_row, polish_row = st.columns([5, 1])
        with topic_row:
            topic_input = st.text_input(
                "Blog Topic",
                value=st.session_state.current_topic,
                label_visibility="visible",
            )
        with polish_row:
            st.markdown("<div style='margin-top:28px'></div>", unsafe_allow_html=True)
            polish_btn_b = st.button("🪄", use_container_width=True,
                                     help="Polish this topic with AI",
                                     key="polish_btn_b")

        if polish_btn_b:
            if not topic_input.strip():
                st.warning("Topic is empty.")
            else:
                with st.spinner("Refining..."):
                    try:
                        polished = topic_polisher(raw_topic=topic_input)
                        st.session_state.current_topic  = polished
                        st.session_state.topic_polished = True
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed: {e}")

        if st.session_state.topic_polished:
            st.caption("✨ AI-polished")

        outline_input = st.text_area(
            "Blog Outline", height=370,
            value=st.session_state.current_outline
        )

        st.divider()
        generate_btn = st.button("🚀 Start Streaming Generation", type="primary", use_container_width=True)
        st.button("🔙 Back to Home", on_click=reset_state, use_container_width=True)

    with right_col:
        header_col1, header_col2 = st.columns([3, 1])
        with header_col1:
            st.subheader("🎨 Content Canvas")
        with header_col2:
            if st.session_state.is_generated:
                st.download_button(
                    label="⬇️ Download .md",
                    data=st.session_state.full_text,
                    file_name=f"{st.session_state.current_topic.replace(' ', '_').lower()}.md",
                    mime="text/markdown",
                    use_container_width=True
                )

        canvas = st.container(height=650, border=True)

        if generate_btn:
            if not topic_input or not outline_input:
                canvas.warning("Please fill in both Topic and Outline on the left.")
            else:
                st.session_state.current_topic   = topic_input
                st.session_state.current_outline = outline_input

                with canvas:
                    output_placeholder = st.empty()
                    with st.spinner("Connecting to optimized Llama 3.3 70B, streaming response..."):
                        try:
                            response_generator = blog_pipeline.stream_generate(
                                topic=st.session_state.current_topic,
                                outline=st.session_state.current_outline
                            )

                            full_text = ""
                            generation_failed = False

                            for chunk in response_generator:
                                if chunk.startswith("⚠️ Connection failed:"):
                                    st.error(chunk)
                                    generation_failed = True
                                    break

                                full_text += chunk
                                output_placeholder.markdown(full_text + " ▌")

                            if not generation_failed and full_text:
                                output_placeholder.markdown(full_text)
                                st.session_state.full_text  = full_text
                                st.session_state.is_generated = True
                                st.rerun()
                            elif not generation_failed:
                                st.warning("Generation returned empty content. Please check the model connection and try again.")

                        except Exception as e:
                            output_placeholder.empty()
                            st.error(f"Generation failed: {e}")

        elif st.session_state.is_generated:
            canvas.markdown(st.session_state.full_text)

        else:
            canvas.info(
                "👈 Workspace is ready. Review your outline on the left and click 'Start Streaming Generation' to begin.")
